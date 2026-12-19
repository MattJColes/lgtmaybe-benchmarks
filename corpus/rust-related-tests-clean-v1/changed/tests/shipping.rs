use shipping::{shipping_fee, PREMIUM_MIN};

#[test]
fn shipping_thresholds() {
    assert_eq!(shipping_fee(4999, false), 500);
    assert_eq!(shipping_fee(5000, false), 0);
    assert_eq!(shipping_fee(PREMIUM_MIN - 1, true), 500);
    assert_eq!(shipping_fee(PREMIUM_MIN, true), 0);
}
