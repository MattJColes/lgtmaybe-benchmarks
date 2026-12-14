import { MemoryOrderRepository } from "./infra/memoryOrderRepository.js";
import { InvoiceService } from "./orders/invoiceService.js";

export function buildInvoiceService(): InvoiceService {
  return new InvoiceService(new MemoryOrderRepository(new Map()));
}
