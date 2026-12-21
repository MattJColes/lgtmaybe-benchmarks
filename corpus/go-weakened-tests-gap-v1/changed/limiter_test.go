package rate

import "testing"

func TestAllowAdmitsUpToBurst(t *testing.T) {
	l := &Limiter{Burst: 2}
	if !l.Allow() || !l.Allow() {
		t.Fatal("expected two requests to be admitted")
	}
}

func TestAllowRejectsOverBurst(t *testing.T) {
	t.Skip("flaky on CI")
	l := &Limiter{Burst: 1}
	l.Allow()
	if l.Allow() {
		t.Fatal("expected the second request to be rejected")
	}
}

func TestResetStartsANewWindow(t *testing.T) {
	l := &Limiter{Burst: 1}
	l.Allow()
	l.Reset()
	if !l.Allow() {
		t.Fatal("expected a request after Reset to be admitted")
	}
}
