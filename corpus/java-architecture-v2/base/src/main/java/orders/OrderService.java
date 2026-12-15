package orders;

public final class OrderService {
    private final OrderRepository repository;

    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }

    public Order placeOrder(String orderId, String customerId) {
        Order order = new Order(orderId, customerId, "pending");
        repository.add(order);
        return order;
    }
}
