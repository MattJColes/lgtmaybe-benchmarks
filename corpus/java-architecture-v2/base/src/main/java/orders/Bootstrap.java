package orders;

import orders.adapters.InMemoryOrderRepository;

public final class Bootstrap {
    private Bootstrap() {}

    public static OrderRepository repository() {
        return new InMemoryOrderRepository();
    }
}
