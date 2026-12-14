package ledger

import (
	"errors"
	"fmt"
)

// Validate checks an entry's sign against its kind before it is posted.
func Validate(e Entry) error {
	switch e.Kind {
	case KindCharge, KindFee:
		if e.Amount <= 0 {
			return errors.New("charge and fee amounts must be positive")
		}
	case KindRefund, KindPayout:
		if e.Amount >= 0 {
			return errors.New("refund and payout amounts must be negative")
		}
	case KindAdjustment:
		if e.Amount == 0 {
			return errors.New("adjustment amount must not be zero")
		}
	default:
		return fmt.Errorf("unknown entry kind %d", e.Kind)
	}
	return nil
}
