package orders;

import java.nio.file.Path;
import orders.adapters.CsvOrderRepository;
import orders.adapters.InMemoryOrderRepository;

public final class Bootstrap {
    private Bootstrap() {}

    /** Returns an in-memory repository when {@code path} is null, otherwise a CSV one. */
    public static OrderRepository repository(Path path) {
        if (path == null) {
            return new InMemoryOrderRepository();
        }
        return new CsvOrderRepository(path);
    }
}
