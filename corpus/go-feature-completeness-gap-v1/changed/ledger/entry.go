package ledger

// Entry is one movement of money, in cents.
type Entry struct {
	Kind    Kind
	Account string
	Amount  int64
}
