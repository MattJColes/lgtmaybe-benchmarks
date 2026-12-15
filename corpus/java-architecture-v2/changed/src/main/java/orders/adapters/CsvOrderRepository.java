package orders.adapters;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;
import java.util.Optional;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import orders.Order;
import orders.OrderRepository;

/** Keeps orders in a CSV file so local runs survive a restart. */
public final class CsvOrderRepository implements OrderRepository {
    private final Path path;

    public CsvOrderRepository(Path path) {
        this.path = path;
    }

    @Override
    public void save(Order order) {
        // Each field is URL-encoded, so commas and line breaks in a value cannot split a row.
        String row = Stream.of(order.orderId(), order.customerId(), order.status())
                .map(field -> URLEncoder.encode(field, StandardCharsets.UTF_8))
                .collect(Collectors.joining(","));
        try {
            Files.writeString(path, row + "\n", StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @Override
    public Optional<Order> get(String orderId) {
        if (!Files.exists(path)) {
            return Optional.empty();
        }
        try (Stream<String> rows = Files.lines(path, StandardCharsets.UTF_8)) {
            return rows.map(row -> Arrays.stream(row.split(",", -1))
                            .map(field -> URLDecoder.decode(field, StandardCharsets.UTF_8))
                            .toList())
                    .filter(fields -> fields.get(0).equals(orderId))
                    .map(fields -> new Order(fields.get(0), fields.get(1), fields.get(2)))
                    .findFirst();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
