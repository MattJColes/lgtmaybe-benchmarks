export interface OrderRow {
  order_id: string;
  customer_ref: string;
  total_cents: number;
  created_at: string;
}

export interface PgClient {
  query(sql: string, params: unknown[]): Promise<OrderRow[]>;
}
