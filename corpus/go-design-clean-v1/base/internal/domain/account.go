package domain

type Account struct {
	ID      string
	Balance int64
}

type AccountReader interface {
	Load(id string) (Account, error)
}

func CanWithdraw(reader AccountReader, id string, amount int64) (bool, error) {
	account, err := reader.Load(id)
	if err != nil {
		return false, err
	}
	return amount > 0 && account.Balance >= amount, nil
}
