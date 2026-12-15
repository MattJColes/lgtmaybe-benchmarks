import { discountFor, type Discount } from "./discounts.ts";

export interface OrderLine {
  readonly sku: string;
  readonly quantity: number;
  readonly weightGrams: number;
  readonly fragile: boolean;
}

export interface QuoteLine {
  readonly sku: string;
  readonly totalCents: number;
  readonly shippingCents: number;
  readonly band: string;
}

export function shippingCents(line: OrderLine): number {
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

export function shippingBand(line: OrderLine): string {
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

export function applyPercentOff(grossCents: number, percent: number): number {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // floor division by 100 does exactly that for non-negative totals.
  return Math.floor((grossCents * (100 - percent) + 50) / 100);
}

const ROUNDING_STRATEGIES = new Map([["halfUp", applyPercentOff]]);

/** Price a bulk order; it can hold thousands of lines and of active discounts. */
export function quote(
  lines: readonly OrderLine[],
  unitCents: ReadonlyMap<string, number>,
  discounts: readonly Discount[],
  today: Date,
  rounding = "halfUp",
): QuoteLine[] {
  const roundNet = ROUNDING_STRATEGIES.get(rounding);
  if (roundNet === undefined) {
    throw new RangeError(`unknown rounding: ${rounding}`);
  }
  const quoted: QuoteLine[] = [];
  for (const line of lines) {
    const unit = unitCents.get(line.sku);
    if (unit === undefined) {
      throw new RangeError(`unknown sku: ${line.sku}`);
    }
    const net = roundNet(unit * line.quantity, discountFor(discounts, line.sku, today));
    quoted.push({ sku: line.sku, totalCents: net, shippingCents: shippingCents(line), band: shippingBand(line) });
  }
  return quoted;
}
