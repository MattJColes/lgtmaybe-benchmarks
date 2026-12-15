import { InMemoryOrderRepository } from "./adapters/memory.js";
import { JsonLinesOrderRepository } from "./adapters/jsonl-file.js";

/** @returns {import("./ports.js").OrderRepository} */
export function repository(path = undefined) {
  if (path === undefined) {
    return new InMemoryOrderRepository();
  }
  return new JsonLinesOrderRepository(path);
}
