import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import java.util.List;

class UsersTest {
    static final List<Object> BOUND = new ArrayList<>();

    @SuppressWarnings("unchecked")
    static <T> T fake(Class<T> type, List<String[]> rows) {
        int[] next = {0};
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, (proxy, method, args) ->
                switch (method.getName()) {
                    case "prepareStatement" -> fake(PreparedStatement.class, rows);
                    case "executeQuery" -> fake(ResultSet.class, rows);
                    case "setString", "setInt" -> BOUND.add(args[1]) ? null : null;
                    case "next" -> next[0]++ < rows.size();
                    case "getString" -> rows.get(next[0] - 1)[(Integer) args[0] - 1];
                    case "close" -> null;
                    default -> throw new UnsupportedOperationException(method.getName());
                });
    }

    public static void main(String[] args) throws Exception {
        User ada = new Users(fake(Connection.class, List.<String[]>of(new String[] {"u1", "Ada"}))).findUser("u1").orElseThrow();
        if (!ada.equals(new User("u1", "Ada"))) throw new AssertionError(ada);
    }
}
