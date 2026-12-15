package quote

type OrderLine struct {
	SKU         string
	Quantity    int64
	WeightGrams int
	Fragile     bool
}

type QuoteLine struct {
	SKU        string
	TotalCents int64
}
