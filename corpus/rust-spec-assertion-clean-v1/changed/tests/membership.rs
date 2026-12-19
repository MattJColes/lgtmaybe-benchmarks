use membership::renewal_expiry;

#[test]
fn renewal_extends_expiry_by_thirty_days() {
    assert_eq!(renewal_expiry(100), 130);
}
