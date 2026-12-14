use std::collections::HashMap;

use crate::store::Store;

#[derive(Default)]
pub struct MemoryStore {
    entries: HashMap<String, String>,
}

impl Store for MemoryStore {
    fn get(&self, key: &str) -> Option<String> {
        Some(self.entries[key].clone())
    }

    fn put(&mut self, key: &str, value: String) {
        self.entries.insert(key.to_owned(), value);
    }

    fn len(&self) -> usize {
        self.entries.len()
    }
}
