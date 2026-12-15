import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

final class Users {
    static final int MAX_SEARCH_RESULTS = 50;

    private final Connection connection;

    Users(Connection connection) {
        this.connection = connection;
    }

    /** Returns the user with {@code id}, or empty. */
    Optional<User> findUser(String id) throws SQLException {
        try (PreparedStatement find = connection.prepareStatement("SELECT id, name FROM users WHERE id = ?")) {
            find.setString(1, id);
            try (ResultSet row = find.executeQuery()) {
                return row.next() ? Optional.of(new User(row.getString(1), row.getString(2))) : Optional.empty();
            }
        }
    }

    /** Escapes LIKE wildcards and the escape character so {@code term} matches literally. */
    static String escapeLike(String term) {
        return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
    }

    /** Returns up to {@code limit} users, ordered by name, whose name contains {@code term} literally. */
    List<User> searchUsers(String term, int limit) throws SQLException {
        if (limit < 1 || limit > MAX_SEARCH_RESULTS) {
            throw new IllegalArgumentException("limit must be between 1 and " + MAX_SEARCH_RESULTS);
        }
        try (PreparedStatement search = connection.prepareStatement(
                "SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT ?")) {
            search.setString(1, "%" + escapeLike(term) + "%");
            search.setInt(2, limit);
            try (ResultSet rows = search.executeQuery()) {
                List<User> users = new ArrayList<>();
                while (rows.next()) {
                    users.add(new User(rows.getString(1), rows.getString(2)));
                }
                return users;
            }
        }
    }
}
