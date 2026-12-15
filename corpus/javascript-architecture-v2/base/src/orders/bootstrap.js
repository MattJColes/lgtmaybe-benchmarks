import { InMemoryOrderRepository } from "./adapters/memory.js";

/** @returns {import("./ports.js").OrderRepository} */
export function repository() {
  return new InMemoryOrderRepository();
}
