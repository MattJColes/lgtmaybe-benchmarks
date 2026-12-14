package ledger

// Kind classifies a ledger entry.
type Kind int

const (
	KindCharge Kind = iota
	KindRefund
	KindPayout
	KindFee
)
