package login

import "testing"

func TestPasswords(t *testing.T) {
	const secret = "correct horse battery staple"
	one, two := Hash(secret), Hash(secret)
	if one == two {
		t.Error("no salt")
	}
	if !Check(secret, one) || !Check(secret, two) || Check(secret+" ", one) || Check("", "") {
		t.Error("Check is wrong")
	}
}

func TestKnownPasswords(t *testing.T) {
	for password, want := range map[string]bool{
		"passwordpassword":             true,
		"QwertyuiopAsdfghjkl":          true,
		"Noor-Aimee-Noor-2026":         true,
		"noor likes the winter garden": false,
		"correct horse battery staple": false,
	} {
		if got := Known("noor", password); got != want {
			t.Errorf("%s: %v", password, got)
		}
	}
}
