package documents

import (
	"container/list"
	"sync"
)

// Key identifies one cached entry.
type Key [2]string

type entry struct {
	key   Key
	value string
}

// BoundedCache is a least-recently-used cache that holds at most capacity entries.
type BoundedCache struct {
	mu       sync.Mutex
	capacity int
	order    *list.List
	entries  map[Key]*list.Element
}

func NewBoundedCache(capacity int) *BoundedCache {
	return &BoundedCache{capacity: capacity, order: list.New(), entries: map[Key]*list.Element{}}
}

func (c *BoundedCache) Get(key Key) (string, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	element, ok := c.entries[key]
	if !ok {
		return "", false
	}
	c.order.MoveToFront(element)
	return element.Value.(*entry).value, true
}

func (c *BoundedCache) Put(key Key, value string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if element, ok := c.entries[key]; ok {
		element.Value.(*entry).value = value
		c.order.MoveToFront(element)
		return
	}
	c.entries[key] = c.order.PushFront(&entry{key, value})
	if c.order.Len() > c.capacity {
		oldest := c.order.Back()
		c.order.Remove(oldest)
		delete(c.entries, oldest.Value.(*entry).key)
	}
}
