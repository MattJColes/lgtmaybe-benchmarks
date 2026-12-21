import { describe, expect, it } from "vitest";

import { applyCoupon } from "./cart";

describe("applyCoupon", () => {
  it("takes the percentage off the total", () => {
    expect(applyCoupon([{ sku: "a", cents: 1000 }], 10)).toBe(900);
  });

  it("rounds the discounted total to the nearest cent", () => {
    expect(applyCoupon([{ sku: "a", cents: 1001 }], 15)).toBe(851);
  });

  it("caps the discount at 50 percent", () => {
    expect(applyCoupon([{ sku: "a", cents: 1000 }], 80)).toBe(500);
  });
});
