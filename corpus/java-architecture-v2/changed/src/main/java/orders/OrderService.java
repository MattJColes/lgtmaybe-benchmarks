package orders;

import java.sql.SQLIntegrityConstraintViolationException;

public final class OrderService {
    private final OrderRepository repository;

    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }

    public Order placeOrder(String orderId, String customerId) {
        Order order = new Order(orderId, customerId, "pending");
        try {
            repository.add(order);
        } catch (IllegalStateException error) {
            if (error.getCause() instanceof SQLIntegrityConstraintViolationException) {
                throw new DuplicateOrder(orderId, error);
            }
            throw error;
        }
        return order;
    }
}
