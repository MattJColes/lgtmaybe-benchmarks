import { InMemoryOrderRepository } from "./adapters/memory.ts";
import type { OrderRepository } from "./ports.ts";

export function repository(): OrderRepository {
  return new InMemoryOrderRepository();
}
