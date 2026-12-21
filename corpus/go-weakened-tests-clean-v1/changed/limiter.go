package rate

// Limiter admits at most Burst requests per window.
type Limiter struct {
	Burst int
	used  int
}

// Allow reports whether one more request fits in the window, and counts it.
func (l *Limiter) Allow() bool {
	if l.used >= l.Burst {
		return false
	}
	l.used++
	return true
}

// Reset starts a new window.
func (l *Limiter) Reset() {
	l.used = 0
}
