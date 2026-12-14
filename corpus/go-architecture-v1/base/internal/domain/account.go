package domain

type BalanceReader interface {
	Balance(id string) (int64, error)
}

func CanWithdraw(reader BalanceReader, id string, amount int64) (bool, error) {
	balance, err := reader.Balance(id)
	if err != nil {
		return false, err
	}
	return amount > 0 && balance >= amount, nil
}
