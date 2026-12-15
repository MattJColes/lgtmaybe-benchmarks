import { discountFor } from "./discounts.js";

export function quoteLine(sku, totalCents, band) {
  return { sku, totalCents, band };
}

class QuoteLineFactory {
  static create(sku, totalCents, band) {
    return quoteLine(sku, totalCents, band);
  }
}

export function shippingBand(line) {
  if (line.weightGrams > 0) {
    if (line.weightGrams <= 500) {
      if (line.fragile) {
        return "padded";
      } else {
        return "letter";
      }
    } else {
      if (line.fragile) {
        return "crate";
      } else {
        return "parcel";
      }
    }
  } else {
    return "digital";
  }
}

export function applyPercentOff(grossCents, percent) {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // floor division by 100 does exactly that for non-negative integer totals.
  return Math.floor((grossCents * (100 - percent) + 50) / 100);
}

/** Price every line of a bulk order; catalogue and discounts hold thousands of entries. */
export function quote(lines, catalogue, discounts) {
  const unitCents = new Map(catalogue.map((item) => [item.sku, item.unitCents]));
  const quoted = [];
  for (const line of lines) {
    if (!unitCents.has(line.sku)) {
      throw new RangeError(`unknown sku: ${line.sku}`);
    }
    const gross = unitCents.get(line.sku) * line.quantity;
    const percent = discountFor(discounts, line.sku);
    const net = applyPercentOff(gross, percent);
    quoted.push(QuoteLineFactory.create(line.sku, net, shippingBand(line)));
  }
  return quoted;
}
