import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Map;

class ProfileClient {
    private static final int MAX_ATTEMPTS = 3;
    private static final DateTimeFormatter GMT_STRING =
            DateTimeFormatter.ofPattern("d MMM yyyy HH:mm:ss 'GMT'", Locale.ENGLISH);

    private final Transport transport;
    private final Sleeper sleeper;
    String lastSuccessAt;

    ProfileClient(Transport transport, Sleeper sleeper) {
        this.transport = transport;
        this.sleeper = sleeper;
    }

    /** Returns the decoded body, or null when the server answers 404. */
    private Map<String, String> get(String path) throws InterruptedException {
        for (int attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
            if (attempt > 0) {
                sleeper.sleep(1000L << (attempt - 1));
            }
            Transport.Response response = transport.request("GET", path);
            if (response.status() == 404) {
                return null;
            }
            if (response.status() < 500) {
                lastSuccessAt = GMT_STRING.format(ZonedDateTime.now(ZoneOffset.UTC));
                return response.body();
            }
        }
        throw new TransportException(path);
    }

    private static Map<String, String> profileFrom(Map<String, String> body) {
        if (body == null) {
            return Map.of();
        }
        return Map.of("id", body.get("id"), "name", body.get("name"));
    }

    Map<String, String> fetchProfile(String userId) throws InterruptedException {
        return profileFrom(get("/users/" + userId));
    }

    void deleteProfile(String userId) {
        if (transport.request("DELETE", "/users/" + userId).status() == 404) {
            throw new ProfileNotFound(userId);
        }
    }
}
