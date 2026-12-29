package frozen

import (
	"testing"

	"example.org/aimee/store/memory"
	"example.org/aimee/store/storetest"
)

func TestContract(t *testing.T) {
	storetest.Test(t, func(*testing.T) storetest.Store { return Store{memory.New()} })
}
