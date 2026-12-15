export interface Order {
  readonly orderId: string;
  readonly customerId: string;
  readonly status: string;
}

/** An order with this id is already stored. */
export class DuplicateOrder extends Error {}
