import java.util.List;
import java.util.Map;

class DocumentsTest {
    static final Map<String, Map<String, String>> ROWS = Map.of(
            "doc-1",
            Map.of("id", "doc-1", "owner", "alice", "title", "Plan", "body", "One. Two.", "revision", "3"));

    static final Database FAKE_DB = new Database() {
        @Override
        public Map<String, String> fetchOne(String sql, List<Object> params) {
            return ROWS.get(params.get(0));
        }

        @Override
        public List<Map<String, String>> fetchAll(String sql, List<Object> params) {
            return List.of();
        }
    };

    public static void main(String[] args) {
        ownerReadsDocument();
        otherUserCannotReadDocument();
        otherUserCannotExportDocument();
    }

    static void ownerReadsDocument() {
        String title = new Documents(FAKE_DB).getDocument(new User("alice"), "doc-1").get("title");
        if (!title.equals("Plan")) throw new AssertionError("owner read " + title);
    }

    static void otherUserCannotReadDocument() {
        try {
            new Documents(FAKE_DB).getDocument(new User("mallory"), "doc-1");
        } catch (DocumentAccessException expected) {
            return;
        }
        throw new AssertionError("mallory read doc-1");
    }

    static void otherUserCannotExportDocument() {
        try {
            new Documents(FAKE_DB).exportDocument(new User("mallory"), "doc-2");
        } catch (DocumentAccessException expected) {
            return;
        }
        throw new AssertionError("mallory exported a document");
    }
}
