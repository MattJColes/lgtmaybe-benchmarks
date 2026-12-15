import { discountFor } from "./discounts.js";

export function quoteLine(sku, totalCents, shipping, band) {
  return { sku, totalCents, shippingCents: shipping, band };
}

export function shippingCents(line) {
  if (line.weightGrams <= 0) {
    return 0;
  }
  if (line.weightGrams <= 500) {
    return line.fragile ? 600 : 350;
  }
  if (line.weightGrams <= 2000) {
    return line.fragile ? 1200 : 800;
  }
  return 2500;
}

export function shippingBand(line) {
  if (line.weightGrams <= 0) {
    return "digital";
  }
  if (line.weightGrams < 500) {
    return line.fragile ? "padded" : "letter";
  }
  if (line.weightGrams <= 2000) {
    return line.fragile ? "fragile-parcel" : "parcel";
  }
  return "freight";
}

export function applyPercentOff(grossCents, percent) {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // floor division by 100 does exactly that for non-negative totals.
  return Math.floor((grossCents * (100 - percent) + 50) / 100);
}

const ROUNDING_STRATEGIES = new Map([["half_up", applyPercentOff]]);

/** Price a bulk order; it can hold thousands of lines and of active discounts. */
export function quote(lines, unitCents, discounts, today, rounding = "half_up") {
  const roundNet = ROUNDING_STRATEGIES.get(rounding);
  const quoted = [];
  for (const line of lines) {
    if (!unitCents.has(line.sku)) {
      throw new RangeError(`unknown sku: ${line.sku}`);
    }
    const gross = unitCents.get(line.sku) * line.quantity;
    const net = roundNet(gross, discountFor(discounts, line.sku, today));
    quoted.push(quoteLine(line.sku, net, shippingCents(line), shippingBand(line)));
  }
  return quoted;
}
