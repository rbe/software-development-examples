package main

import (
	"errors"
	"fmt"
	"strconv"

	"example.org/aimee/chat"
	"example.org/aimee/core"
	"example.org/aimee/secret"
)

// answering connects Aimee to the language model at this address, and says where the notes go.
func answering(aimee *core.Aimee, tally core.Tally, address string) (*core.Aimee, error) {
	key, err := secret.Read("AIMEE_CHAT_KEY")
	if err != nil {
		return nil, err
	}
	model, err := chat.New(address, setting("AIMEE_CHAT_MODEL", "local"), key)
	if err != nil {
		return nil, err
	}
	limit, err := strconv.Atoi(setting("AIMEE_ASK_LIMIT", "200"))
	if err != nil || limit < 0 {
		return nil, errors.New("AIMEE_ASK_LIMIT needs a number of questions for one day")
	}
	fmt.Printf("Each question goes to %s, with up to five notes. At most %d a day\n", address, limit)
	return aimee.WithModel(model, tally, limit), nil
}
