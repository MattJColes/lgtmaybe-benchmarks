package ledger

// Kind classifies a ledger entry.
type Kind int

const (
	KindCharge Kind = iota
	KindRefund
	KindPayout
	KindFee
	// KindAdjustment is an internal correction posted by finance. Adjustments
	// never appear on customer statements.
	KindAdjustment
)
