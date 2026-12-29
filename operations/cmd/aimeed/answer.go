package main

import (
	"errors"
	"log/slog"
	"strconv"

	"example.org/aimee/chat"
	"example.org/aimee/core"
	"example.org/aimee/measure"
	"example.org/aimee/secret"
)

// answering connects Aimee to the language model at this address, and says where the notes go.
func answering(aimee *core.Aimee, tally core.Tally, address string, numbers *measure.Numbers) (*core.Aimee, error) {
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
	slog.Info("each question goes to a model, with up to five notes", "address", address, "a day", limit)
	return aimee.WithModel(countedModel{model, numbers}, countedTally{tally, numbers}, limit), nil
}
