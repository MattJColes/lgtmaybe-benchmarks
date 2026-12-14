package ledger

// Book keeps running totals for one account.
type Book struct {
	Revenue int64
	Payouts int64
}

func (b *Book) addRevenue(e Entry) { b.Revenue += e.Amount }

func (b *Book) addPayout(e Entry) { b.Payouts += e.Amount }

var posters = map[Kind]func(*Book, Entry){
	KindCharge: (*Book).addRevenue,
	KindRefund: (*Book).addRevenue,
	KindPayout: (*Book).addPayout,
	KindFee:    (*Book).addRevenue,
}

// Post applies a validated entry to the book.
func (b *Book) Post(e Entry) {
	posters[e.Kind](b, e)
}
