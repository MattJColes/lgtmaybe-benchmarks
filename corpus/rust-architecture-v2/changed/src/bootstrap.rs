use crate::adapters::kv::KvOrderRepository;
use crate::adapters::memory::InMemoryOrderRepository;
use crate::kv::Table;
use crate::ports::OrderRepository;

/// Uses the key-value table when the caller passes one, memory otherwise.
pub fn repository(table: Option<Table<(String, String)>>) -> Box<dyn OrderRepository> {
    match table {
        Some(table) => Box::new(KvOrderRepository::new(table)),
        None => Box::new(InMemoryOrderRepository::default()),
    }
}
