package shipping

const PremiumMin = 2500

func ShippingFee(subtotal int, premium bool) int {
	if premium && subtotal >= PremiumMin {
		return 0
	}
	if subtotal >= 5000 {
		return 0
	}
	return 500
}
