package orders.adapters;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import orders.DuplicateOrder;
import orders.Order;
import orders.OrderRepository;

public final class InMemoryOrderRepository implements OrderRepository {
    private final Map<String, Order> orders = new ConcurrentHashMap<>();

    @Override
    public void add(Order order) {
        if (orders.putIfAbsent(order.orderId(), order) != null) {
            throw new DuplicateOrder(order.orderId());
        }
    }

    @Override
    public Optional<Order> get(String orderId) {
        return Optional.ofNullable(orders.get(orderId));
    }
}
