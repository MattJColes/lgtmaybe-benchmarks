use std::fs::{File, OpenOptions};
use std::io::{self, BufRead, BufReader, ErrorKind, Write};
use std::path::PathBuf;

use crate::model::Order;
use crate::ports::{OrderError, OrderRepository};

/// Keeps orders in a tab-separated file so local runs survive a restart.
pub struct FileOrderRepository {
    path: PathBuf,
}

impl FileOrderRepository {
    pub fn new(path: PathBuf) -> Self {
        Self { path }
    }
}

impl OrderRepository for FileOrderRepository {
    fn save(&mut self, order: &Order) -> Result<(), OrderError> {
        let mut file = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&self.path)
            .map_err(storage)?;
        let fields = [&order.order_id, &order.customer_id, &order.status].map(|f| escape(f));
        writeln!(file, "{}", fields.join("\t")).map_err(storage)
    }

    fn get(&self, order_id: &str) -> Result<Option<Order>, OrderError> {
        let file = match File::open(&self.path) {
            Ok(file) => file,
            Err(error) if error.kind() == ErrorKind::NotFound => return Ok(None),
            Err(error) => return Err(storage(error)),
        };
        for line in BufReader::new(file).lines() {
            let line = line.map_err(storage)?;
            let fields: Vec<String> = line.split('\t').map(unescape).collect();
            let [id, customer_id, status] = fields.as_slice() else {
                return Err(OrderError::Storage(format!("malformed order line: {line}")));
            };
            if id == order_id {
                return Ok(Some(Order {
                    order_id: id.clone(),
                    customer_id: customer_id.clone(),
                    status: status.clone(),
                }));
            }
        }
        Ok(None)
    }
}

fn storage(error: io::Error) -> OrderError {
    OrderError::Storage(error.to_string())
}

// Tabs and newlines inside a field are escaped so every order stays on one line.
fn escape(field: &str) -> String {
    let mut escaped = String::with_capacity(field.len());
    for c in field.chars() {
        match c {
            '\\' => escaped.push_str("\\\\"),
            '\t' => escaped.push_str("\\t"),
            '\n' => escaped.push_str("\\n"),
            '\r' => escaped.push_str("\\r"),
            other => escaped.push(other),
        }
    }
    escaped
}

fn unescape(field: &str) -> String {
    let mut plain = String::with_capacity(field.len());
    let mut chars = field.chars();
    while let Some(c) = chars.next() {
        if c != '\\' {
            plain.push(c);
            continue;
        }
        match chars.next() {
            Some('t') => plain.push('\t'),
            Some('n') => plain.push('\n'),
            Some('r') => plain.push('\r'),
            Some(other) => plain.push(other),
            None => plain.push('\\'),
        }
    }
    plain
}
