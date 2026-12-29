package store

// User is somebody who may log in. Password is a hash, never the password itself.
type User struct {
	ID       int64
	Name     string
	Password string
}

// The kinds of tokens. A session is a login, a device is a browser that has logged in before.
const (
	Session = "session"
	Device  = "device"
)
