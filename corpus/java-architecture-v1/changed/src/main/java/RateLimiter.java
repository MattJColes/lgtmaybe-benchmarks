/** Decides whether a caller may proceed under a per-key rate limit. */
public interface RateLimiter {
    /**
     * Tries to take one permit for the given key.
     *
     * @return true when a permit was taken, false when the key is over its limit.
     *     Never throws: callers treat false as "try again later".
     */
    boolean tryAcquire(String key);

    /** Restores the key's full allowance. */
    void refill(String key);
}
