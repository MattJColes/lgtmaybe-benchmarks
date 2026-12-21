import { describe, expect, it } from "vitest";

import { applyCoupon } from "./cart";

describe("applyCoupon", () => {
  it("takes the percentage off the total", () => {
    expect(applyCoupon([{ sku: "a", cents: 1000 }], 10)).toBe(900);
  });

  it("rounds to the nearest cent", () => {
    expect(applyCoupon([{ sku: "a", cents: 1001 }], 15)).toBe(851);
  });
});
