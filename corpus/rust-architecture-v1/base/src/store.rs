/// Key-value storage behind the session cache.
pub trait Store {
    /// Returns the value for `key`, or `None` when the key is missing.
    ///
    /// Never panics: callers treat `None` as a cache miss.
    fn get(&self, key: &str) -> Option<String>;

    fn put(&mut self, key: &str, value: String);
}
