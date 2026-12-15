package quote

import (
	"fmt"
	"time"
)

type OrderLine struct {
	SKU         string
	Quantity    int64
	WeightGrams int
	Fragile     bool
}

type QuoteLine struct {
	SKU           string
	TotalCents    int64
	ShippingCents int64
	Band          string
}

func ShippingCents(line OrderLine) int64 {
	if line.WeightGrams <= 0 {
		return 0
	}
	if line.WeightGrams <= 500 {
		if line.Fragile {
			return 600
		}
		return 350
	}
	if line.WeightGrams <= 2000 {
		if line.Fragile {
			return 1200
		}
		return 800
	}
	return 2500
}

func ShippingBand(line OrderLine) string {
	if line.WeightGrams <= 0 {
		return "digital"
	}
	if line.WeightGrams < 500 {
		if line.Fragile {
			return "padded"
		}
		return "letter"
	}
	if line.WeightGrams <= 2000 {
		if line.Fragile {
			return "fragile-parcel"
		}
		return "parcel"
	}
	return "freight"
}

// ApplyPercentOff rounds to the nearest cent, halves upwards: adding 50 before the
// integer division by 100 does exactly that for non-negative totals.
func ApplyPercentOff(grossCents int64, percent int) int64 {
	return (grossCents*int64(100-percent) + 50) / 100
}

var roundingStrategies = map[string]func(int64, int) int64{"half_up": ApplyPercentOff}

// Quote prices a bulk order; it can hold thousands of lines and of active discounts.
func Quote(lines []OrderLine, unitCents map[string]int64, discounts []Discount, now time.Time, rounding string) ([]QuoteLine, error) {
	roundNet, ok := roundingStrategies[rounding]
	if !ok {
		return nil, fmt.Errorf("unknown rounding: %q", rounding)
	}
	quoted := make([]QuoteLine, 0, len(lines))
	for _, line := range lines {
		unit, ok := unitCents[line.SKU]
		if !ok {
			return nil, fmt.Errorf("unknown sku: %q", line.SKU)
		}
		net := roundNet(unit*line.Quantity, DiscountFor(discounts, line.SKU, now))
		quoted = append(quoted, QuoteLine{line.SKU, net, ShippingCents(line), ShippingBand(line)})
	}
	return quoted, nil
}
