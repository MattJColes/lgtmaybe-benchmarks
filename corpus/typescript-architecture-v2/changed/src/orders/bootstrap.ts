import { JsonLinesOrderRepository } from "./adapters/jsonLinesFile.ts";
import { InMemoryOrderRepository } from "./adapters/memory.ts";
import type { OrderRepository } from "./ports.ts";

export function repository(path?: string): OrderRepository {
  if (path === undefined) {
    return new InMemoryOrderRepository();
  }
  return new JsonLinesOrderRepository(path);
}
