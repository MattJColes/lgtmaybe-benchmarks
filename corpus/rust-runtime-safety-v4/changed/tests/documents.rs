use std::collections::HashMap;

use app::{export_document, get_document, Database, Document, Param, User};

struct FakeDb {
    rows: HashMap<String, Document>,
}

impl FakeDb {
    fn new() -> Self {
        let doc = Document {
            id: "doc-1".into(),
            owner: "alice".into(),
            title: "Plan".into(),
            body: "One. Two.".into(),
            revision: "3".into(),
        };
        Self {
            rows: HashMap::from([(doc.id.clone(), doc)]),
        }
    }
}

impl Database for FakeDb {
    fn fetch_one(&self, _sql: &str, params: &[Param]) -> Option<Document> {
        match params.first() {
            Some(Param::Text(id)) => self.rows.get(*id).cloned(),
            _ => None,
        }
    }

    fn fetch_all(&self, _sql: &str, _params: &[Param]) -> Vec<Document> {
        Vec::new()
    }
}

fn user(name: &str) -> User {
    User { name: name.into() }
}

#[test]
fn owner_reads_document() {
    let doc = get_document(&FakeDb::new(), &user("alice"), "doc-1").unwrap();
    assert_eq!(doc.title, "Plan");
}

#[test]
fn other_user_cannot_read_document() {
    assert!(get_document(&FakeDb::new(), &user("mallory"), "doc-1").is_err());
}

#[test]
fn other_user_cannot_export_document() {
    assert!(export_document(&FakeDb::new(), &user("mallory"), "doc-2").is_err());
}
