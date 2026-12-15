pub struct CatalogueItem {
    pub sku: String,
    pub unit_cents: u64,
}

pub struct OrderLine {
    pub sku: String,
    pub quantity: u64,
    pub weight_grams: u32,
    pub fragile: bool,
}

#[derive(Debug, PartialEq, Eq)]
pub struct QuoteLine {
    pub sku: String,
    pub total_cents: u64,
    pub band: &'static str,
}
