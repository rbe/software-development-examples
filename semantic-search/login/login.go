// Package login knows who may use Aimee. It knows nothing about notes.
package login

// User is somebody who may log in.
type User struct {
	ID   int64
	Name string
}

// The kinds of tokens. A session is a login, a device is a browser that has logged in before.
const (
	Session = "session"
	Device  = "device"
)
