import type { Order } from "../orders/order.js";

interface OrderBody {
  id: string;
  customerId: string;
  totalCents: number;
}

export class OrdersApi {
  constructor(private readonly baseUrl: string) {}

  async getOrder(id: string): Promise<Order | undefined> {
    const response = await fetch(`${this.baseUrl}/orders/${encodeURIComponent(id)}`);
    if (response.status === 404) {
      return undefined;
    }
    if (!response.ok) {
      throw new Error(`orders API returned ${response.status}`);
    }
    const body = (await response.json()) as OrderBody;
    return { id: body.id, customerId: body.customerId, totalCents: body.totalCents };
  }
}
