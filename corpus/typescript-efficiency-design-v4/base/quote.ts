export interface OrderLine {
  readonly sku: string;
  readonly quantity: number;
  readonly weightGrams: number;
  readonly fragile: boolean;
}

export interface QuoteLine {
  readonly sku: string;
  readonly totalCents: number;
}
