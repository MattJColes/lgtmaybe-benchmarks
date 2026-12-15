import type { Order } from "./model.ts";

export interface OrderRepository {
  /** Store a new order; throw DuplicateOrder if its orderId is already stored. */
  add(order: Order): void;

  /** Return the stored order with `orderId`, or undefined. */
  get(orderId: string): Order | undefined;
}
