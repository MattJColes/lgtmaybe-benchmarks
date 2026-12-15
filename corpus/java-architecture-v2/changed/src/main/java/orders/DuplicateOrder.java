package orders;

/** An order with this id is already stored. */
public final class DuplicateOrder extends RuntimeException {
    public DuplicateOrder(String orderId, Throwable cause) {
        super(orderId, cause);
    }

    public DuplicateOrder(String orderId) {
        this(orderId, null);
    }
}
