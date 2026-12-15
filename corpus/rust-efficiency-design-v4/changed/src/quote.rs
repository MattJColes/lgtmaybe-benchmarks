use std::collections::HashMap;

use crate::discounts::{discount_for, Discount};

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

#[derive(Debug, PartialEq, Eq)]
pub struct UnknownSku(pub String);

pub struct QuoteLineFactory;

impl QuoteLineFactory {
    pub fn create(sku: &str, total_cents: u64, band: &'static str) -> QuoteLine {
        QuoteLine {
            sku: sku.to_owned(),
            total_cents,
            band,
        }
    }
}

pub fn shipping_band(line: &OrderLine) -> &'static str {
    if line.weight_grams > 0 {
        if line.weight_grams <= 500 {
            if line.fragile {
                "padded"
            } else {
                "letter"
            }
        } else {
            if line.fragile {
                "crate"
            } else {
                "parcel"
            }
        }
    } else {
        "digital"
    }
}

pub fn apply_percent_off(gross_cents: u64, percent: u8) -> u64 {
    // Finance rounds to the nearest cent, halves upwards: adding 50 before the
    // integer division by 100 does exactly that.
    (gross_cents * (100 - u64::from(percent.min(100))) + 50) / 100
}

/// Prices every line of a bulk order; catalogue and discounts hold thousands of entries.
pub fn quote(
    lines: &[OrderLine],
    catalogue: &[CatalogueItem],
    discounts: &[Discount],
) -> Result<Vec<QuoteLine>, UnknownSku> {
    let unit_cents: HashMap<&str, u64> = catalogue
        .iter()
        .map(|item| (item.sku.as_str(), item.unit_cents))
        .collect();
    let mut quoted = Vec::with_capacity(lines.len());
    for line in lines {
        let unit = unit_cents
            .get(line.sku.as_str())
            .ok_or_else(|| UnknownSku(line.sku.clone()))?;
        let gross = unit * line.quantity;
        let percent = discount_for(discounts, &line.sku);
        let net = apply_percent_off(gross, percent);
        quoted.push(QuoteLineFactory::create(&line.sku, net, shipping_band(line)));
    }
    Ok(quoted)
}
