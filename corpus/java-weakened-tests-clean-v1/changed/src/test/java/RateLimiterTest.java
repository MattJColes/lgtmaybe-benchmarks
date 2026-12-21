import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

class RateLimiterTest {
    @Nested
    class OverTheBurst {
        @Test
        void rejectsTheNextRequest() {
            RateLimiter limiter = new RateLimiter(1);
            assertTrue(limiter.allow());
            assertFalse(limiter.allow());
        }
    }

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
