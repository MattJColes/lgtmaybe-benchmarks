package orders;

public final class OrderService {
    private final OrderRepository repository;

    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }

    public Order placeOrder(String orderId, String customerId) {
        Order order = new Order(orderId, customerId, "pending");
        repository.save(order);
        return order;
    }

    public Order confirmOrder(String orderId) {
        Order confirmed = repository.get(orderId)
                .orElseThrow(() -> new IllegalArgumentException("unknown order " + orderId))
                .withStatus("confirmed");
        repository.save(confirmed);
        return confirmed;
    }
}
