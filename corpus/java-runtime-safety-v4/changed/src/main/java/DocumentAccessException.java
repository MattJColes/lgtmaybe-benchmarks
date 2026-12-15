/** Thrown for missing and forbidden documents alike, so callers cannot probe for IDs. */
class DocumentAccessException extends RuntimeException {
    DocumentAccessException(String docId) {
        super(docId);
    }
}
