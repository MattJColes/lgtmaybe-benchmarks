//! Document access for the team workspace.

pub mod cache;

use std::error::Error;
use std::fmt;
use std::num::{NonZeroU32, NonZeroUsize};

use cache::BoundedCache;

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

pub fn export_document(
    db: &dyn Database,
    user: &User,
    doc_id: &str,
) -> Result<String, DocumentAccessError> {
    eprintln!("export of {doc_id} requested by {}", user.name);
    let doc = load(db, doc_id)?;
    Ok([doc.title, doc.body].join("\n"))
}

pub struct Summarizer {
    cache: BoundedCache<(String, String), String>,
}

impl Default for Summarizer {
    fn default() -> Self {
        Self {
            cache: BoundedCache::new(512),
        }
    }
}

impl Summarizer {
    pub fn summarize(
        &mut self,
        db: &dyn Database,
        user: &User,
        doc_id: &str,
        max_sentences: NonZeroUsize,
    ) -> Result<String, DocumentAccessError> {
        let doc = get_document(db, user, doc_id)?;
        let key = (doc.id, doc.revision);
        if let Some(summary) = self.cache.get(&key) {
            return Ok(summary);
        }
        let summary = first_sentences(&doc.body, max_sentences.get());
        self.cache.put(key, summary.clone());
        Ok(summary)
    }
}

fn first_sentences(body: &str, max_sentences: usize) -> String {
    let mut words = Vec::new();
    let mut sentences = 0;
    for word in body.split_whitespace() {
        words.push(word);
        if word.ends_with(|c: char| matches!(c, '.' | '!' | '?')) {
            sentences += 1;
            if sentences == max_sentences {
                break;
            }
        }
    }
    words.join(" ")
}

#[derive(Clone, Copy, Debug)]
pub enum SortOrder {
    Title,
    TitleDesc,
}

impl SortOrder {
    fn sql(self) -> &'static str {
        match self {
            SortOrder::Title => "title ASC",
            SortOrder::TitleDesc => "title DESC",
        }
    }
}

/// Returns one zero-based page of the user's documents and whether another page follows.
pub fn list_documents(
    db: &dyn Database,
    user: &User,
    sort: SortOrder,
    page: u32,
    page_size: NonZeroU32,
) -> Result<(Vec<Document>, bool), &'static str> {
    if page_size.get() > 100 {
        return Err("page_size must be at most 100");
    }
    let limit = u64::from(page_size.get());
    // Fetch one row beyond the page: its presence says whether a next page exists.
    let mut rows = db.fetch_all(
        &format!(
            "SELECT id, owner, title, body, revision FROM documents WHERE owner = ? ORDER BY {} LIMIT ? OFFSET ?",
            sort.sql()
        ),
        &[Param::Text(&user.name), Param::Int(limit + 1), Param::Int(u64::from(page) * limit)],
    );
    let has_more = rows.len() as u64 > limit;
    rows.truncate(page_size.get() as usize);
    Ok((rows, has_more))
}
