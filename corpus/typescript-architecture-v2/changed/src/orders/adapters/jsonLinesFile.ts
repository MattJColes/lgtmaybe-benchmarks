import { appendFileSync, existsSync, readFileSync } from "node:fs";

import type { Order } from "../model.ts";
import type { OrderRepository } from "../ports.ts";

/** Keeps orders in a JSON Lines file so local runs survive a restart. */
export class JsonLinesOrderRepository implements OrderRepository {
  readonly #path: string;

  constructor(path: string) {
    this.#path = path;
  }

  save(order: Order): void {
    // JSON.stringify escapes newlines inside values, so each record stays on one line.
    const record = JSON.stringify([order.orderId, order.customerId, order.status]);
    appendFileSync(this.#path, record + "\n", "utf8");
  }

  get(orderId: string): Order | undefined {
    if (!existsSync(this.#path)) {
      return undefined;
    }
    for (const line of readFileSync(this.#path, "utf8").split("\n")) {
      if (line === "") {
        continue;
      }
      const [storedId, customerId, status] = JSON.parse(line) as [string, string, string];
      if (storedId === orderId) {
        return { orderId: storedId, customerId, status };
      }
    }
    return undefined;
  }
}
