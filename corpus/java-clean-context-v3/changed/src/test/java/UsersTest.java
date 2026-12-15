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

        BOUND.clear();
        List<User> found = new Users(fake(Connection.class, List.<String[]>of(new String[] {"u2", "Grace_Hopper"})))
                .searchUsers("e_H", 20);
        if (!found.equals(List.of(new User("u2", "Grace_Hopper")))) throw new AssertionError(found);
        if (!BOUND.equals(List.of("%e\\_H%", 20))) throw new AssertionError(BOUND);
        if (!Users.escapeLike("100%\\").equals("100\\%\\\\")) throw new AssertionError(Users.escapeLike("100%\\"));
        try {
            new Users(fake(Connection.class, List.of())).searchUsers("a", 0);
            throw new AssertionError("limit 0 accepted");
        } catch (IllegalArgumentException expected) {
            // limit is bounded
        }
    }
}
