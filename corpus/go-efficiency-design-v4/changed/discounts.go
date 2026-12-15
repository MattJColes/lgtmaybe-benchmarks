package quote

import (
	"fmt"
	"time"
)

type Discount struct {
	SKU     string
	Percent int
	Starts  time.Time
	Ends    time.Time
}

// NewDiscount validates that percent is between 0 and 100.
func NewDiscount(sku string, percent int, starts, ends time.Time) (Discount, error) {
	if percent < 0 || percent > 100 {
		return Discount{}, fmt.Errorf("percent must be between 0 and 100, got %d", percent)
	}
	return Discount{SKU: sku, Percent: percent, Starts: starts, Ends: ends}, nil
}

// DiscountFor returns the best percentage discount for sku active at now (Ends is exclusive), or 0.
func DiscountFor(discounts []Discount, sku string, now time.Time) int {
	best := 0
	for _, discount := range discounts {
		active := !now.Before(discount.Starts) && now.Before(discount.Ends)
		if discount.SKU == sku && active && discount.Percent > best {
			best = discount.Percent
		}
	}
	return best
}
