package orders;

public record Order(String orderId, String customerId, String status) {
    public Order withStatus(String newStatus) {
        return new Order(orderId, customerId, newStatus);
    }
}
