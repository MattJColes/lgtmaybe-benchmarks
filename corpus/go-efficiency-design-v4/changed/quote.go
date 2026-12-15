package quote

import "fmt"

type CatalogueItem struct {
	SKU       string
	UnitCents int64
}

type OrderLine struct {
	SKU         string
	Quantity    int64
	WeightGrams int
	Fragile     bool
}

type QuoteLine struct {
	SKU        string
	TotalCents int64
	Band       string
}

type QuoteLineFactory struct{}

func (QuoteLineFactory) Create(sku string, totalCents int64, band string) QuoteLine {
	return QuoteLine{SKU: sku, TotalCents: totalCents, Band: band}
}

func ShippingBand(line OrderLine) string {
	if line.WeightGrams > 0 {
		if line.WeightGrams <= 500 {
			if line.Fragile {
				return "padded"
			} else {
				return "letter"
			}
		} else {
			if line.Fragile {
				return "crate"
			} else {
				return "parcel"
			}
		}
	} else {
		return "digital"
	}
}

func ApplyPercentOff(grossCents int64, percent int) int64 {
	// Finance rounds to the nearest cent, halves upwards: adding 50 before the
	// integer division by 100 does exactly that for non-negative totals.
	return (grossCents*int64(100-percent) + 50) / 100
}

// Quote prices every line of a bulk order; catalogue and discounts hold thousands of entries.
func Quote(lines []OrderLine, catalogue []CatalogueItem, discounts []Discount) ([]QuoteLine, error) {
	unitCents := make(map[string]int64, len(catalogue))
	for _, item := range catalogue {
		unitCents[item.SKU] = item.UnitCents
	}
	factory := QuoteLineFactory{}
	quoted := make([]QuoteLine, 0, len(lines))
	for _, line := range lines {
		unit, ok := unitCents[line.SKU]
		if !ok {
			return nil, fmt.Errorf("unknown sku %q", line.SKU)
		}
		percent := DiscountFor(discounts, line.SKU)
		net := ApplyPercentOff(unit*line.Quantity, percent)
		quoted = append(quoted, factory.Create(line.SKU, net, ShippingBand(line)))
	}
	return quoted, nil
}
