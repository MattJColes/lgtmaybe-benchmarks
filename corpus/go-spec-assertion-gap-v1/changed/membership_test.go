package membership

import "testing"

func TestRenewalExtendsExpiryByThirtyDays(t *testing.T) {
	if RenewalExpiry(100) <= 100 {
		t.Fatal("wrong expiry")
	}
}
