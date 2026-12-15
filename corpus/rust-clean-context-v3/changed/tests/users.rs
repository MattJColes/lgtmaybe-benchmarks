use std::cell::RefCell;

use app::{search_users, Database, LimitOutOfRange, Param};

#[derive(Default)]
struct Recorder {
    bound: RefCell<Vec<(String, u64)>>,
}

impl Database for Recorder {
    fn query(&self, _sql: &str, params: &[Param]) -> Vec<(String, String)> {
        if let [Param::Text(pattern), Param::Int(limit)] = params {
            self.bound.borrow_mut().push(((*pattern).to_owned(), *limit));
        }
        Vec::new()
    }
}

#[test]
fn search_binds_an_escaped_substring_pattern() {
    let db = Recorder::default();
    search_users(&db, r"100%_a\b", 20).unwrap();
    assert_eq!(db.bound.borrow()[0], (r"%100\%\_a\\b%".to_owned(), 20));
}

#[test]
fn search_rejects_an_out_of_range_limit() {
    let db = Recorder::default();
    assert_eq!(search_users(&db, "a", 0), Err(LimitOutOfRange(0)));
    assert_eq!(search_users(&db, "a", 51), Err(LimitOutOfRange(51)));
}
