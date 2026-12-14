import java.util.HashMap;
import java.util.Map;

public final class TokenBucketLimiter implements RateLimiter {
    private final int capacity;
    private final Map<String, Integer> tokens = new HashMap<>();

    public TokenBucketLimiter(int capacity) {
        this.capacity = capacity;
    }

    @Override
    public synchronized boolean tryAcquire(String key) {
        int left = tokens.getOrDefault(key, capacity);
        if (left == 0) {
            return false;
        }
        tokens.put(key, left - 1);
        return true;
    }

    public synchronized void refill(String key) {
        tokens.put(key, capacity);
    }
}
