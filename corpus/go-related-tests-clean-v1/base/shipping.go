package shipping

const PremiumMin = 5000

func ShippingFee(subtotal int, premium bool) int {
	if subtotal >= 5000 {
		return 0
	}
	return 500
}
