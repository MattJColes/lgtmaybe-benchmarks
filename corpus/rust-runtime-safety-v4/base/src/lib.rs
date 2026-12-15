//! Document access for the team workspace.

pub mod cache;

use std::error::Error;
use std::fmt;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Document {
    pub id: String,
    pub owner: String,
    pub title: String,
    pub body: String,
    pub revision: String,
}

pub enum Param<'a> {
    Text(&'a str),
    Int(u64),
}

pub trait Database {
    fn fetch_one(&self, sql: &str, params: &[Param]) -> Option<Document>;

    fn fetch_all(&self, sql: &str, params: &[Param]) -> Vec<Document>;
}

/// Returned for missing and forbidden documents alike, so callers cannot probe for IDs.
#[derive(Debug, PartialEq, Eq)]
pub struct DocumentAccessError(pub String);

impl fmt::Display for DocumentAccessError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "document {} is not available", self.0)
    }
}

impl Error for DocumentAccessError {}

pub struct User {
    pub name: String,
}

fn load(db: &dyn Database, doc_id: &str) -> Result<Document, DocumentAccessError> {
    db.fetch_one(
        "SELECT id, owner, title, body, revision FROM documents WHERE id = ?",
        &[Param::Text(doc_id)],
    )
    .ok_or_else(|| DocumentAccessError(doc_id.to_owned()))
}

fn authorize(user: &User, doc: &Document) -> Result<(), DocumentAccessError> {
    if doc.owner == user.name {
        Ok(())
    } else {
        Err(DocumentAccessError(doc.id.clone()))
    }
}

pub fn get_document(
    db: &dyn Database,
    user: &User,
    doc_id: &str,
) -> Result<Document, DocumentAccessError> {
    let doc = load(db, doc_id)?;
    authorize(user, &doc)?;
    Ok(doc)
}
