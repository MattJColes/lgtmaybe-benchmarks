import java.util.List;
import java.util.Map;

/** Document access for the team workspace. */
final class Documents {
    private final Database db;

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
}
