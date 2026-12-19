package membership

import "testing"

func TestRenewalExtendsExpiryByThirtyDays(t *testing.T) {
	if RenewalExpiry(100) != 130 {
		t.Fatal("wrong expiry")
	}
}
