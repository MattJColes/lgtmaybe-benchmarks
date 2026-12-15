use std::collections::HashMap;

use crate::discounts::{discount_for, Discount, EpochDay};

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
    pub shipping_cents: u64,
    pub band: &'static str,
}

#[derive(Debug, PartialEq, Eq)]
pub enum QuoteError {
    UnknownSku(String),
    UnknownRounding(String),
}

pub fn shipping_cents(line: &OrderLine) -> u64 {
    if line.weight_grams == 0 {
        return 0;
    }
    if line.weight_grams <= 500 {
        return if line.fragile { 600 } else { 350 };
    }
    if line.weight_grams <= 2000 {
        return if line.fragile { 1200 } else { 800 };
    }
    2500
}

pub fn shipping_band(line: &OrderLine) -> &'static str {
    if line.weight_grams == 0 {
        return "digital";
    }
    if line.weight_grams < 500 {
        return if line.fragile { "padded" } else { "letter" };
    }
    if line.weight_grams <= 2000 {
        return if line.fragile { "fragile-parcel" } else { "parcel" };
    }
    "freight"
}

// Finance rounds to the nearest cent, halves upwards: adding 50 before the
// integer division by 100 does exactly that. `percent` is at most 100.
fn apply_percent_off(gross_cents: u64, percent: u8) -> u64 {
    (gross_cents * u64::from(100 - percent) + 50) / 100
}

const ROUNDING_STRATEGIES: &[(&str, fn(u64, u8) -> u64)] = &[("half_up", apply_percent_off)];

/// Prices a bulk order; it can hold thousands of lines and of active discounts.
pub fn quote(
    lines: &[OrderLine],
    unit_cents: &HashMap<String, u64>,
    discounts: &[Discount],
    today: EpochDay,
    rounding: &str,
) -> Result<Vec<QuoteLine>, QuoteError> {
    let round_net = ROUNDING_STRATEGIES
        .iter()
        .find(|(name, _)| *name == rounding)
        .map(|(_, strategy)| *strategy)
        .ok_or_else(|| QuoteError::UnknownRounding(rounding.to_owned()))?;
    let mut quoted = Vec::with_capacity(lines.len());
    for line in lines {
        let unit = unit_cents
            .get(&line.sku)
            .ok_or_else(|| QuoteError::UnknownSku(line.sku.clone()))?;
        let gross = unit * line.quantity;
        let net = round_net(gross, discount_for(discounts, &line.sku, today));
        quoted.push(QuoteLine {
            sku: line.sku.clone(),
            total_cents: net,
            shipping_cents: shipping_cents(line),
            band: shipping_band(line),
        });
    }
    Ok(quoted)
}
