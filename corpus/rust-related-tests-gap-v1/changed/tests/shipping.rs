use shipping::shipping_fee;

#[test]
fn shipping_thresholds() {
    assert_eq!(shipping_fee(4999, false), 500);
    assert_eq!(shipping_fee(5000, false), 0);
}
