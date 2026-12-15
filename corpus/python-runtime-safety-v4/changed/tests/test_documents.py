import pytest

from documents import DocumentAccessError, User, export_document, get_document

ROWS = {
    "doc-1": {"id": "doc-1", "owner": "alice", "title": "Plan", "body": "One. Two.", "revision": "3"}
}


class FakeDb:
    def fetch_one(self, sql, params):
        return ROWS.get(params[0])


def test_owner_reads_document():
    assert get_document(FakeDb(), User("alice"), "doc-1")["title"] == "Plan"


def test_other_user_cannot_read_document():
    with pytest.raises(DocumentAccessError):
        get_document(FakeDb(), User("mallory"), "doc-1")


def test_other_user_cannot_export_document():
    with pytest.raises(DocumentAccessError):
        export_document(FakeDb(), User("mallory"), "doc-2")
