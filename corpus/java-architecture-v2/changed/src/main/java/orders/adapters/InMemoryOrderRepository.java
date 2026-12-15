package orders.adapters;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import orders.Order;
import orders.OrderRepository;

public final class InMemoryOrderRepository implements OrderRepository {
    private final Map<String, Order> orders = new ConcurrentHashMap<>();

    @Override
    public void save(Order order) {
        orders.put(order.orderId(), order);
    }

    @Override
    public Optional<Order> get(String orderId) {
        return Optional.ofNullable(orders.get(orderId));
    }
}
