import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Optional;

final class Users {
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
}
