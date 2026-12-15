use crate::adapters::memory::InMemoryOrderRepository;
use crate::ports::OrderRepository;

pub fn repository() -> Box<dyn OrderRepository> {
    Box::new(InMemoryOrderRepository::default())
}
