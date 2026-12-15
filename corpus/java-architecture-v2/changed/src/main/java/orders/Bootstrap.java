package orders;

import java.sql.Connection;
import orders.adapters.InMemoryOrderRepository;
import orders.adapters.JdbcOrderRepository;

public final class Bootstrap {
    private Bootstrap() {}

    public static OrderRepository repository() {
        return new InMemoryOrderRepository();
    }

    /** Uses the database behind a connection the caller owns and closes. */
    public static OrderRepository repository(Connection connection) {
        return new JdbcOrderRepository(connection);
    }
}
