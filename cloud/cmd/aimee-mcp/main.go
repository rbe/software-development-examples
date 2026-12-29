// aimee-mcp lets another assistant search in the notes of one user and read them. It speaks the
// Model Context Protocol over standard input and output, and it changes nothing.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"example.org/aimee/core"
	"example.org/aimee/store/sqlite"
)

func main() {
	log.SetFlags(0) // the log goes to standard error, because standard output belongs to the protocol
	if err := run(context.Background(), os.Getenv("AIMEE_DB"), os.Getenv("AIMEE_OWNER")); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context, database, name string) error {
	if database == "" || name == "" {
		return errors.New("aimee-mcp needs AIMEE_DB, the database, and AIMEE_OWNER, the user whose notes it may read")
	}
	store, err := sqlite.OpenReadOnly(database, time.Now)
	if err != nil {
		return err
	}
	defer store.Close()
	owner, err := ownerOf(store, name)
	if err != nil {
		return err
	}
	aimee := core.New(core.Ways{"best": core.Best(store)}, store, time.Now)
	return newServer(aimee, owner).Run(ctx, &mcp.StdioTransport{})
}

func ownerOf(store *sqlite.Store, name string) (core.Owner, error) {
	users, err := store.Users()
	if err != nil {
		return 0, err
	}
	for _, user := range users {
		if user.Name == name {
			return core.Owner(user.ID), nil
		}
	}
	return 0, fmt.Errorf("AIMEE_OWNER: there is no user %q", name)
}
