package orders.adapters;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Optional;
import orders.Order;
import orders.OrderRepository;

/** Keeps orders in a JDBC database so local runs survive a restart. */
public final class JdbcOrderRepository implements OrderRepository {
    private final Connection connection;

    public JdbcOrderRepository(Connection connection) {
        this.connection = connection;
    }

    @Override
    public void add(Order order) {
        try (PreparedStatement insert = connection.prepareStatement(
                "INSERT INTO orders (order_id, customer_id, status) VALUES (?, ?, ?)")) {
            insert.setString(1, order.orderId());
            insert.setString(2, order.customerId());
            insert.setString(3, order.status());
            insert.executeUpdate();
        } catch (SQLException error) {
            throw new IllegalStateException("could not store order " + order.orderId(), error);
        }
    }

    @Override
    public Optional<Order> get(String orderId) {
        try (PreparedStatement select = connection.prepareStatement(
                "SELECT order_id, customer_id, status FROM orders WHERE order_id = ?")) {
            select.setString(1, orderId);
            try (ResultSet row = select.executeQuery()) {
                return row.next()
                        ? Optional.of(new Order(row.getString(1), row.getString(2), row.getString(3)))
                        : Optional.empty();
            }
        } catch (SQLException error) {
            throw new IllegalStateException("could not load order " + orderId, error);
        }
    }
}
