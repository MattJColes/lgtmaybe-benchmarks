import java.util.List;
import java.util.Map;

record Page(List<Map<String, String>> rows, boolean hasNext) {}
