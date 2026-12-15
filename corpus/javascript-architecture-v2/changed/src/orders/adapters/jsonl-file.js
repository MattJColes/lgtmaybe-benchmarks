import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { order } from "../model.js";

/** Keeps orders in a JSON Lines file so local runs survive a restart. */
export class JsonLinesOrderRepository {
  #path;

  constructor(path) {
    this.#path = path;
  }

  save(stored) {
    // JSON.stringify escapes embedded newlines, so each record stays on one line.
    const record = [stored.orderId, stored.customerId, stored.status];
    appendFileSync(this.#path, `${JSON.stringify(record)}\n`, "utf8");
  }

  get(orderId) {
    if (!existsSync(this.#path)) {
      return undefined;
    }
    for (const line of readFileSync(this.#path, "utf8").split("\n")) {
      if (line === "") {
        continue;
      }
      const [id, customerId, status] = JSON.parse(line);
      if (id === orderId) {
        return order(id, customerId, status);
      }
    }
    return undefined;
  }
}
