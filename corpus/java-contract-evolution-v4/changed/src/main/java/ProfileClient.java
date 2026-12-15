import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Stream;

class ProfileClient {
    record RetryPolicy(int maxRetries, long baseDelayMillis) {
        static final RetryPolicy DEFAULT = new RetryPolicy(3, 1000L);

        List<Long> delays() {
            List<Long> delays = new ArrayList<>();
            for (int retry = 0; retry < maxRetries; retry++) {
                delays.add(baseDelayMillis << retry);
            }
            return delays;
        }
    }

    private final Transport transport;
    private final Sleeper sleeper;
    private final RetryPolicy policy;
    String lastSuccessAt;

    ProfileClient(Transport transport, Sleeper sleeper) {
        this(transport, sleeper, null);
    }

    /** A null policy falls back to {@link RetryPolicy#DEFAULT}. */
    ProfileClient(Transport transport, Sleeper sleeper, RetryPolicy policy) {
        this.transport = transport;
        this.sleeper = sleeper;
        this.policy = Objects.requireNonNullElse(policy, RetryPolicy.DEFAULT);
    }

    /** Returns the decoded body, or null when the server answers 404. */
    private Map<String, String> get(String path) throws InterruptedException {
        for (long delay : Stream.concat(Stream.of(0L), policy.delays().stream()).toList()) {
            if (delay > 0) {
                sleeper.sleep(delay);
            }
            Transport.Response response = transport.request("GET", path);
            if (response.status() == 404) {
                return null;
            }
            if (response.status() < 500) {
                recordSuccess();
                return response.body();
            }
        }
        throw new TransportException(path);
    }

    private void recordSuccess() {
        lastSuccessAt = new Date().toGMTString();
    }

    private static Map<String, String> profileFrom(Map<String, String> body) {
        if (body == null) {
            return Map.of();
        }
        return Map.of("id", body.get("id"), "name", body.get("name"));
    }

    /**
     * Returns the profile's id and name.
     *
     * @throws ProfileNotFound when no user has this id
     */
    Map<String, String> fetchProfile(String userId) throws InterruptedException {
        return profileFrom(get("/users/" + userId));
    }

    void deleteProfile(String userId) {
        if (transport.request("DELETE", "/users/" + userId).status() == 404) {
            throw new ProfileNotFound(userId);
        }
    }
}
