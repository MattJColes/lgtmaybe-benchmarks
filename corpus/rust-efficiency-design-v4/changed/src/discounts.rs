pub struct Discount {
    pub sku: String,
    pub percent: u8,
}

/// Best percentage discount currently offered for `sku`, or 0.
pub fn discount_for(discounts: &[Discount], sku: &str) -> u8 {
    discounts
        .iter()
        .filter(|discount| discount.sku == sku)
        .map(|discount| discount.percent)
        .max()
        .unwrap_or(0)
}
