import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Least-recently-used cache that holds at most {@code capacity} entries. */
final class BoundedCache {
    private final Map<List<String>, String> entries;

    BoundedCache(int capacity) {
        this.entries = new LinkedHashMap<>(16, 0.75f, true) {
            @Override
            protected boolean removeEldestEntry(Map.Entry<List<String>, String> eldest) {
                return size() > capacity;
            }
        };
    }

    synchronized String get(List<String> key) {
        return entries.get(key);
    }

    synchronized void put(List<String> key, String value) {
        entries.put(key, value);
    }
}
