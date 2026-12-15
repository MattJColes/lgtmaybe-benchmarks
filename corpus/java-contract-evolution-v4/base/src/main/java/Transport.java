import java.util.Map;

interface Transport {
    Response request(String method, String path);

    record Response(int status, Map<String, String> body) {}
}
