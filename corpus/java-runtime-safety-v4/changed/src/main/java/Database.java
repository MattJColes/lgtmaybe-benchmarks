import java.util.List;
import java.util.Map;

interface Database {
    /** Returns the first matching row, or null when nothing matches. */
    Map<String, String> fetchOne(String sql, List<Object> params);

    List<Map<String, String>> fetchAll(String sql, List<Object> params);
}
