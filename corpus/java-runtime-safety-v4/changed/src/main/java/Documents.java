import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.logging.Logger;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/** Document access for the team workspace. */
final class Documents {
    private static final Logger LOGGER = Logger.getLogger(Documents.class.getName());
    private static final List<String> EXPORT_FIELDS = List.of("title", "body");
    private static final Map<String, String> SORT_ORDERS =
            Map.of("title", "title ASC", "titleDesc", "title DESC");
    private static final int MAX_PAGE_SIZE = 100;
    private static final Pattern SENTENCE_END = Pattern.compile("(?<=[.!?])\\s+");

    private final Database db;
    private final BoundedCache summaries = new BoundedCache(512);

    Documents(Database db) {
        this.db = db;
    }

    private Map<String, String> load(String docId) {
        Map<String, String> row = db.fetchOne(
                "SELECT id, owner, title, body, revision FROM documents WHERE id = ?", List.of(docId));
        if (row == null) {
            throw new DocumentAccessException(docId);
        }
        return row;
    }

    private static void authorize(User user, Map<String, String> row) {
        if (!row.get("owner").equals(user.name())) {
            throw new DocumentAccessException(row.get("id"));
        }
    }

    Map<String, String> getDocument(User user, String docId) {
        Map<String, String> row = load(docId);
        authorize(user, row);
        return row;
    }

    String exportDocument(User user, String docId) {
        LOGGER.info(() -> "export of " + docId + " requested by " + user.name());
        Map<String, String> row = load(docId);
        return EXPORT_FIELDS.stream().map(row::get).collect(Collectors.joining("\n"));
    }

    String summarize(User user, String docId, int maxSentences) {
        if (maxSentences < 1) {
            throw new IllegalArgumentException("maxSentences must be >= 1");
        }
        Map<String, String> row = getDocument(user, docId);
        List<String> key = List.of(row.get("id"), row.get("revision"));
        String summary = summaries.get(key);
        if (summary == null) {
            List<String> sentences = Arrays.asList(SENTENCE_END.split(row.get("body")));
            summary = String.join(" ", sentences.subList(0, Math.min(maxSentences, sentences.size())));
            summaries.put(key, summary);
        }
        return summary;
    }

    /** Returns one zero-based page of the user's documents and whether another page follows. */
    Page listDocuments(User user, String sort, int page, int pageSize) {
        String order = SORT_ORDERS.get(sort);
        if (order == null) {
            throw new IllegalArgumentException("unknown sort: " + sort);
        }
        if (page < 0 || pageSize < 1 || pageSize > MAX_PAGE_SIZE) {
            throw new IllegalArgumentException("page must be >= 0 and pageSize within 1.." + MAX_PAGE_SIZE);
        }
        // Fetch one row beyond the page: its presence says whether a next page exists.
        List<Map<String, String>> rows = db.fetchAll(
                "SELECT id, title FROM documents WHERE owner = ? ORDER BY " + order + " LIMIT ? OFFSET ?",
                List.of(user.name(), pageSize + 1, (long) page * pageSize));
        return new Page(rows.subList(0, Math.min(pageSize, rows.size())), rows.size() > pageSize);
    }
}
