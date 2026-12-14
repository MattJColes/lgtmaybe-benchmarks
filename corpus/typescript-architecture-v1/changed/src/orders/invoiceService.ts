import type { OrderRepository } from "./ports.js";

export class InvoiceService {
  constructor(private readonly orders: OrderRepository) {}

  async amountDue(orderId: string): Promise<number> {
    const order = await this.orders.find(orderId);
    if (order === undefined) {
      throw new Error(`order ${orderId} not found`);
    }
    return order.total_cents;
  }
}
