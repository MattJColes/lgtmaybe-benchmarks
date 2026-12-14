import java.io.IOException;
import java.io.Writer;
import java.math.BigDecimal;
import java.util.List;

/** Writes orders as an RFC 4180 CSV report for the finance export. */
public final class OrderCsvReport {
    private static final String HEADER = "id,customer,total";

    public void write(List<Order> orders, Writer out) throws IOException {
        out.write(HEADER);
        out.write("\r\n");
        for (Order order : orders) {
            out.write(row(order));
            out.write("\r\n");
        }
        out.flush();
    }

    String row(Order order) {
        String total = BigDecimal.valueOf(order.totalCents(), 2).toPlainString();
        return field(order.id()) + "," + field(order.customer()) + "," + total;
    }

    private static String field(String value) {
        boolean quote = value.contains(",") || value.contains("\"")
                || value.contains("\n") || value.contains("\r");
        if (!quote) {
            return value;
        }
        return "\"" + value.replace("\"", "\"\"") + "\"";
    }
}
