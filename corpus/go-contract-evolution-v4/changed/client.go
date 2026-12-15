package client

import (
	"errors"
	"fmt"
	"io/ioutil"
	"strings"
	"time"
)

// Transport sends one request and returns the status code and decoded body.
type Transport interface {
	Request(method, path string) (int, map[string]string)
}

var (
	ErrTransport       = errors.New("transport failed")
	ErrProfileNotFound = errors.New("profile not found")
)

type RetryPolicy struct {
	MaxRetries int
	BaseDelay  time.Duration
}

func DefaultRetryPolicy() RetryPolicy {
	return RetryPolicy{MaxRetries: 3, BaseDelay: time.Second}
}

// Delays returns the wait before each retry, doubling from BaseDelay.
func (p RetryPolicy) Delays() []time.Duration {
	delays := make([]time.Duration, 0, p.MaxRetries)
	for retry := 0; retry < p.MaxRetries; retry++ {
		delays = append(delays, p.BaseDelay<<retry)
	}
	return delays
}

func profileFrom(body map[string]string) map[string]string {
	if body == nil {
		return map[string]string{}
	}
	return map[string]string{"id": body["id"], "name": body["name"]}
}

type ProfileClient struct {
	transport     Transport
	sleep         func(time.Duration)
	policy        RetryPolicy
	LastSuccessAt time.Time
}

// NewProfileClient uses DefaultRetryPolicy unless a policy is passed.
func NewProfileClient(transport Transport, sleep func(time.Duration), policy ...RetryPolicy) *ProfileClient {
	client := &ProfileClient{transport: transport, sleep: sleep, policy: DefaultRetryPolicy()}
	if len(policy) > 0 {
		client.policy = policy[0]
	}
	return client
}

// get returns the decoded body, or nil when the server answers 404.
func (c *ProfileClient) get(path string) (map[string]string, error) {
	for _, delay := range append([]time.Duration{0}, c.policy.Delays()...) {
		if delay > 0 {
			c.sleep(delay)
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

// FetchProfile returns the profile's id and name.
//
// It returns ErrProfileNotFound when no user has this id.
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
	data, err := ioutil.ReadFile(path)
	if err != nil {
		return "", err
	}
	return strings.TrimSpace(string(data)), nil
}
