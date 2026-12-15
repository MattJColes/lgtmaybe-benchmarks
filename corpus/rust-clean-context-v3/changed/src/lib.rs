pub enum Param<'a> {
    Text(&'a str),
    Int(u64),
}

pub trait Database {
    fn query(&self, sql: &str, params: &[Param]) -> Vec<(String, String)>;
}

/// Returns the (id, name) of one user, or `None`.
pub fn find_user(db: &dyn Database, user_id: &str) -> Option<(String, String)> {
    db.query("SELECT id, name FROM users WHERE id = ?", &[Param::Text(user_id)])
        .into_iter()
        .next()
}

pub const MAX_SEARCH_RESULTS: u64 = 50;

#[derive(Debug, PartialEq, Eq)]
pub struct LimitOutOfRange(pub u64);

/// Escapes LIKE wildcards and the escape character so `term` matches literally.
fn escape_like(term: &str) -> String {
    term.replace('\\', r"\\").replace('%', r"\%").replace('_', r"\_")
}

/// Returns up to `limit` (id, name) pairs whose name contains `term`, ordered by name.
///
/// Case sensitivity follows the database's LIKE collation.
pub fn search_users(
    db: &dyn Database,
    term: &str,
    limit: u64,
) -> Result<Vec<(String, String)>, LimitOutOfRange> {
    if !(1..=MAX_SEARCH_RESULTS).contains(&limit) {
        return Err(LimitOutOfRange(limit));
    }
    let pattern = format!("%{}%", escape_like(term));
    Ok(db.query(
        r"SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\' ORDER BY name LIMIT ?",
        &[Param::Text(&pattern), Param::Int(limit)],
    ))
}
