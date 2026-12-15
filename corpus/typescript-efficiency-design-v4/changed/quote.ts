import { discountFor, type Discount } from "./discounts.ts";

export interface CatalogueItem {
  readonly sku: string;
  readonly unitCents: number;
}

export interface OrderLine {
  readonly sku: string;
  readonly quantity: number;
  readonly weightGrams: number;
  readonly fragile: boolean;
}

export interface QuoteLine {
  readonly sku: string;
  readonly totalCents: number;
  readonly band: string;
}

class QuoteLineFactory {
  static create(sku: string, totalCents: number, band: string): QuoteLine {
    return { sku, totalCents, band };
  }
}

export function shippingBand(line: OrderLine): string {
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

export function applyPercentOff(grossCents: number, percent: number): number {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // floored division by 100 does exactly that for non-negative integer totals.
  return Math.floor((grossCents * (100 - percent) + 50) / 100);
}

/** Price every line of a bulk order; catalogue and discounts hold thousands of entries. */
export function quote(
  lines: readonly OrderLine[],
  catalogue: readonly CatalogueItem[],
  discounts: readonly Discount[],
): QuoteLine[] {
  const unitCents = new Map(catalogue.map((item) => [item.sku, item.unitCents]));
  const quoted: QuoteLine[] = [];
  for (const line of lines) {
    const unit = unitCents.get(line.sku);
    if (unit === undefined) {
      throw new RangeError(`unknown sku: ${line.sku}`);
    }
    const gross = unit * line.quantity;
    const percent = discountFor(discounts, line.sku);
    const net = applyPercentOff(gross, percent);
    quoted.push(QuoteLineFactory.create(line.sku, net, shippingBand(line)));
  }
  return quoted;
}
