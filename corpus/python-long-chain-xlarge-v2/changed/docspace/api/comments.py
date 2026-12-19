"""Handlers for commenting on documents and watching them."""

from __future__ import annotations

from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.activity.recorder import Recorder
from docspace.api.fields import clean_text
from docspace.documents.comments import Comment, CommentStore
from docspace.documents.store import Document, DocumentStore
from docspace.errors import Invalid, NotAllowed, NotFound
from docspace.notifications import NoticeKind, Notifier
from docspace.storage.database import Database
from docspace.users import User, UserStore

LONGEST_COMMENT = 5_000


class CommentApi:
    def __init__(
        self,
        db: Database,
        users: UserStore,
        documents: DocumentStore,
        comments: CommentStore,
        recorder: Recorder,
        notifier: Notifier,
        policy: AccessPolicy,
    ) -> None:
        self._db = db
        self._users = users
        self._documents = documents
        self._comments = comments
        self._recorder = recorder
        self._notifier = notifier
        self._policy = policy

    def add(self, user_id: str, document_id: str, version: int, body: str) -> dict[str, object]:
        """Comment on the version that is on the person's screen."""
        document = self._allowed(user_id, document_id)
        if not 1 <= version <= document.version:
            raise Invalid("the document has no such version")
        body = clean_text(body, "a comment", LONGEST_COMMENT)
        with self._db.transaction():
            comment = self._comments.add(document.id, version, user_id, body)
            self._announce(comment, document)
        return {"id": comment.id}

    def reply(self, user_id: str, comment_id: str, body: str) -> dict[str, object]:
        """Answer a comment. Threads have one level, so a reply cannot be answered itself."""
        thread = self._comments.get(comment_id)
        document = self._documents.get(thread.document_id)
        if self._policy.document_role(user_id, document) is None:
            raise NotFound("no such comment")
        if thread.parent_id is not None:
            raise Invalid("reply to the comment that started the thread")
        if thread.resolved:
            raise Invalid("this thread is resolved")
        body = clean_text(body, "a comment", LONGEST_COMMENT)
        with self._db.transaction():
            comment = self._comments.reply(thread, user_id, body)
            self._announce(comment, document)
        return {"id": comment.id}

    def threads(
        self, user_id: str, document_id: str, *, resolved: bool = False
    ) -> list[dict[str, object]]:
        document = self._allowed(user_id, document_id)
        threads = self._comments.threads(document.id, resolved=resolved)
        comments = [comment for thread in threads for comment in (thread.comment, *thread.replies)]
        authors = self._users.many(comment.author_id for comment in comments)
        return [
            {
                **_shown(thread.comment, authors),
                "version": thread.comment.version,
                "replies": [_shown(reply, authors) for reply in thread.replies],
            }
            for thread in threads
        ]

    def resolve(self, user_id: str, comment_id: str) -> None:
        """Mark a thread as resolved.

        People with the editor or owner role may resolve any thread on the document. Readers may
        resolve only the threads they started themselves.
        """
        comment = self._own_or(Role.EDITOR, user_id, comment_id)
        if comment.parent_id is not None:
            raise Invalid("resolve the comment that started the thread")
        self._comments.resolve(comment.id)

    def delete(self, user_id: str, comment_id: str) -> None:
        """Delete a comment. Owners may delete any on the document, others only their own."""
        self._comments.delete(self._own_or(Role.OWNER, user_id, comment_id).id)

    def watch(self, user_id: str, document_id: str) -> None:
        self._notifier.watch(self._allowed(user_id, document_id).id, user_id)

    def unwatch(self, user_id: str, document_id: str) -> None:
        """Stop watching. This works without access too, so nobody is stuck with a document."""
        self._notifier.unwatch(document_id, user_id)

    def watching(self, user_id: str) -> list[dict[str, object]]:
        """The documents a person watches and can still open, by title."""
        watched = self._documents.many(self._notifier.watched_by(user_id))
        return [
            {"id": document.id, "title": document.title}
            for document in self._policy.readable(user_id, watched)
        ]

    def _announce(self, comment: Comment, document: Document) -> None:
        self._recorder.comment(comment, document)
        self._notifier.tell_watchers(NoticeKind.COMMENTED, document, comment.author_id)

    def _allowed(self, user_id: str, document_id: str) -> Document:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.READER)
        return document

    def _own_or(self, needed: Role, user_id: str, comment_id: str) -> Comment:
        comment = self._comments.get(comment_id)
        document = self._documents.get(comment.document_id)
        role = self._policy.document_role(user_id, document)
        if role is None:
            raise NotFound("no such comment")
        if comment.author_id != user_id and role < needed:
            raise NotAllowed("this is somebody else's comment")
        return comment


def _shown(comment: Comment, authors: dict[str, User]) -> dict[str, object]:
    return {
        "id": comment.id,
        "author": authors[comment.author_id].name,
        "body": comment.body,
        "created_at": comment.created_at,
    }
