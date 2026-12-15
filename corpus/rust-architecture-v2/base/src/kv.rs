//! Embedded key-value table shared by the storage adapters.

use std::collections::btree_map::Entry;
use std::collections::BTreeMap;
use std::error::Error;
use std::fmt;

#[derive(Debug, PartialEq, Eq)]
pub enum KvError {
    DuplicateKey(String),
}

impl fmt::Display for KvError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            KvError::DuplicateKey(key) => write!(f, "key {key} already exists"),
        }
    }
}

impl Error for KvError {}

pub struct Table<V> {
    rows: BTreeMap<String, V>,
}

impl<V> Default for Table<V> {
    fn default() -> Self {
        Self {
            rows: BTreeMap::new(),
        }
    }
}

impl<V> Table<V> {
    /// Inserts `value` under `key`, failing if the key is already present.
    pub fn insert_unique(&mut self, key: &str, value: V) -> Result<(), KvError> {
        match self.rows.entry(key.to_owned()) {
            Entry::Occupied(_) => Err(KvError::DuplicateKey(key.to_owned())),
            Entry::Vacant(slot) => {
                slot.insert(value);
                Ok(())
            }
        }
    }

    pub fn get(&self, key: &str) -> Option<&V> {
        self.rows.get(key)
    }
}
