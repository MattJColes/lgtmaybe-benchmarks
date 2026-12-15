package quote

type Discount struct {
	SKU     string
	Percent int
}

// DiscountFor returns the best percentage discount currently offered for sku, or 0.
func DiscountFor(discounts []Discount, sku string) int {
	best := 0
	for _, discount := range discounts {
		if discount.SKU == sku && discount.Percent > best {
			best = discount.Percent
		}
	}
	return best
}
