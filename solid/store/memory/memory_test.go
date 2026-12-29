package memory

import (
	"testing"

	"example.org/aimee/store/storetest"
)

func TestContract(t *testing.T) {
	storetest.Test(t, func(*testing.T) storetest.Store { return New() })
}
