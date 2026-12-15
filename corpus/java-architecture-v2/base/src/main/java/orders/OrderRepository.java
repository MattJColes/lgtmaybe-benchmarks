package orders;

import java.util.Optional;

public interface OrderRepository {
    /** Stores {@code order}, replacing any stored order with the same orderId. */
    void save(Order order);

    /** Returns the stored order with {@code orderId}, or empty. */
    Optional<Order> get(String orderId);
}
