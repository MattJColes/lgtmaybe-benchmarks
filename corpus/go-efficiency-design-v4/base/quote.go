package quote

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
