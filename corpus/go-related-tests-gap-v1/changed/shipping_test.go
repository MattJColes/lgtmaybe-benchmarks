package shipping

import "testing"

func TestShippingThresholds(t *testing.T) {
	if ShippingFee(4999, false) != 500 {
		t.Fatal("wrong standard fee")
	}
	if ShippingFee(5000, false) != 0 {
		t.Fatal("wrong standard fee")
	}
}
