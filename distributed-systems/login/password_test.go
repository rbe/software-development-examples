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
