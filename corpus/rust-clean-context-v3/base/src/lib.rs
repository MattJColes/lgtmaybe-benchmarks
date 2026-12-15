pub enum Param<'a> {
    Text(&'a str),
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
