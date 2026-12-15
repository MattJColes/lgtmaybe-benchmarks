import type { Order } from "./model.ts";
import type { OrderRepository } from "./ports.ts";

export function placeOrder(repository: OrderRepository, orderId: string, customerId: string): Order {
  const order: Order = { orderId, customerId, status: "pending" };
  repository.add(order);
  return order;
}
