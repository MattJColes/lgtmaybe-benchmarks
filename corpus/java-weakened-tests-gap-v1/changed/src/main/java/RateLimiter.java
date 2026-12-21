/** Admits at most a fixed number of requests per window. */
public final class RateLimiter {
    private final int burst;
    private int used;

    public RateLimiter(int burst) {
        this.burst = burst;
    }

    /** Returns whether one more request fits in the window, and counts it. */
    public boolean allow() {
        if (used >= burst) {
            return false;
        }
        used++;
        return true;
    }

    /** Returns how many more requests the window admits. */
    public int remaining() {
        return burst - used;
    }
}
