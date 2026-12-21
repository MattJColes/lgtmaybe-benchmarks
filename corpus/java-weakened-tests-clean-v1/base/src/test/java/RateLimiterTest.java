import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RateLimiterTest {
    @Test
    void rejectsRequestsOverTheBurst() {
        RateLimiter limiter = new RateLimiter(1);
        assertTrue(limiter.allow());
        assertFalse(limiter.allow());
    }

    @Test
    void admitsUpToTheBurst() {
        RateLimiter limiter = new RateLimiter(2);
        assertTrue(limiter.allow());
        assertTrue(limiter.allow());
    }
}
