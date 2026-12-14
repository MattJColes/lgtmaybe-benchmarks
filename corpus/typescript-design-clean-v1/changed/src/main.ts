import { HttpOrderRepository } from "./infra/httpOrderRepository.js";
import { OrdersApi } from "./infra/ordersApi.js";
import { InvoiceService } from "./orders/invoiceService.js";

export function buildInvoiceService(ordersUrl: string): InvoiceService {
  return new InvoiceService(new HttpOrderRepository(new OrdersApi(ordersUrl)));
}
