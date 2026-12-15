/// Days since 1970-01-01.
pub type EpochDay = u32;

#[derive(Debug, PartialEq, Eq)]
pub struct InvalidPercent(pub u8);

pub struct Discount {
    pub sku: String,
    percent: u8,
    pub starts: EpochDay,
    pub ends: EpochDay,
}

impl Discount {
    pub fn new(
        sku: &str,
        percent: u8,
        starts: EpochDay,
        ends: EpochDay,
    ) -> Result<Self, InvalidPercent> {
        if percent > 100 {
            return Err(InvalidPercent(percent));
        }
        Ok(Self {
            sku: sku.to_owned(),
            percent,
            starts,
            ends,
        })
    }
}

/// Best percentage discount for `sku` active on `today` (`ends` is exclusive), or 0.
pub fn discount_for(discounts: &[Discount], sku: &str, today: EpochDay) -> u8 {
    discounts
        .iter()
        .filter(|discount| {
            discount.sku == sku && discount.starts <= today && today < discount.ends
        })
        .map(|discount| discount.percent)
        .max()
        .unwrap_or(0)
}
