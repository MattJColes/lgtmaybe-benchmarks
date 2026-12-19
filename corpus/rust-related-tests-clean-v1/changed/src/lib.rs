pub const PREMIUM_MIN: u32 = 2500;

pub fn shipping_fee(subtotal: u32, premium: bool) -> u32 {
    if premium && subtotal >= PREMIUM_MIN {
        return 0;
    }
    if subtotal >= 5000 { 0 } else { 500 }
}
