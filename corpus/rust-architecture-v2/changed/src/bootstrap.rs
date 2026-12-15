use std::path::PathBuf;

use crate::adapters::file::FileOrderRepository;
use crate::adapters::memory::InMemoryOrderRepository;
use crate::ports::OrderRepository;

pub fn repository(path: Option<PathBuf>) -> Box<dyn OrderRepository> {
    match path {
        Some(path) => Box::new(FileOrderRepository::new(path)),
        None => Box::new(InMemoryOrderRepository::default()),
    }
}
