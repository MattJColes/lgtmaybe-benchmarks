import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RateLimiterTest {
    @Test
    void admitsUpToTheBurst() {
        RateLimiter limiter = new RateLimiter(2);
        assertTrue(limiter.allow());
        assertTrue(limiter.allow());
    }

    @Test
    void remainingCountsDown() {
        RateLimiter limiter = new RateLimiter(2);
        limiter.allow();
        assertEquals(1, limiter.remaining());
    }
}
