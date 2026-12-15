package orders;

import java.util.Optional;

public interface OrderRepository {
    /** Stores a new order; throws {@link DuplicateOrder} if its orderId is already stored. */
    void add(Order order);

    /** Returns the stored order with {@code orderId}, or empty. */
    Optional<Order> get(String orderId);
}
