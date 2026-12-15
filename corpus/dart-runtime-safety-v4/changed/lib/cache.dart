/// Least-recently-used cache that holds at most [capacity] entries.
class BoundedCache {
  final int capacity;
  final Map<Object, String> _entries = {};

  BoundedCache(this.capacity);

  String? get(Object key) {
    final value = _entries.remove(key);
    if (value != null) {
      _entries[key] = value;
    }
    return value;
  }

  void put(Object key, String value) {
    _entries.remove(key);
    _entries[key] = value;
    if (_entries.length > capacity) {
      _entries.remove(_entries.keys.first);
    }
  }
}
