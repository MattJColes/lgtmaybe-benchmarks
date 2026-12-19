pub const PREMIUM_MIN: u32 = 5000;

pub fn shipping_fee(subtotal: u32, _premium: bool) -> u32 {
    if subtotal >= 5000 { 0 } else { 500 }
}
