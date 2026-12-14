package ledger

// CustomerVisible reports whether an entry kind appears on customer statements.
func CustomerVisible(k Kind) bool {
	switch k {
	case KindCharge, KindRefund, KindPayout, KindFee:
		return true
	default:
		return false
	}
}
