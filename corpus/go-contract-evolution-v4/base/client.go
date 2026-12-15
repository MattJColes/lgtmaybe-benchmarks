package client

import (
	"errors"
	"fmt"
	"os"
	"strings"
	"time"
)

const maxAttempts = 3

// Transport sends one request and returns the status code and decoded body.
type Transport interface {
	Request(method, path string) (int, map[string]string)
}

var (
	ErrTransport       = errors.New("transport failed")
	ErrProfileNotFound = errors.New("profile not found")
)

func profileFrom(body map[string]string) map[string]string {
	if body == nil {
		return map[string]string{}
	}
	return map[string]string{"id": body["id"], "name": body["name"]}
}

type ProfileClient struct {
	transport     Transport
	sleep         func(time.Duration)
	LastSuccessAt time.Time
}

func NewProfileClient(transport Transport, sleep func(time.Duration)) *ProfileClient {
	return &ProfileClient{transport: transport, sleep: sleep}
}

// get returns the decoded body, or nil when the server answers 404.
func (c *ProfileClient) get(path string) (map[string]string, error) {
	for attempt := 0; attempt < maxAttempts; attempt++ {
		if attempt > 0 {
			c.sleep(time.Second << (attempt - 1))
		}
		status, body := c.transport.Request("GET", path)
		if status == 404 {
			return nil, nil
		}
		if status < 500 {
			c.LastSuccessAt = time.Now().UTC()
			return body, nil
		}
	}
	return nil, fmt.Errorf("%w: %s", ErrTransport, path)
}

func (c *ProfileClient) FetchProfile(userID string) (map[string]string, error) {
	body, err := c.get("/users/" + userID)
	if err != nil {
		return nil, err
	}
	return profileFrom(body), nil
}

func (c *ProfileClient) DeleteProfile(userID string) error {
	status, _ := c.transport.Request("DELETE", "/users/"+userID)
	if status == 404 {
		return fmt.Errorf("%w: %s", ErrProfileNotFound, userID)
	}
	return nil
}

// ReadUserAgent loads the User-Agent value configured for this client.
func ReadUserAgent(path string) (string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	return strings.TrimSpace(string(data)), nil
}
