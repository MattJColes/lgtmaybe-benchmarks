import type { Order } from "./model.ts";

export interface OrderRepository {
  /** Store `order`, replacing any stored order with the same orderId. */
  save(order: Order): void;

  /** Return the stored order with `orderId`, or undefined. */
  get(orderId: string): Order | undefined;
}
