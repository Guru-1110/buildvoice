export type Product = {
  sku: string;
  name: string;
  tamil: string;
  category: string;
  unit: string;
  price: number;
  stock: number;
};
export type Customer = { id: number; name: string; available: number };
export type Inventory = { products: Product[]; customers: Customer[] };
export type Health = {
  status: string;
  speech: "live" | "replay" | "unavailable";
  examples: string[];
};
export type Line = {
  source: string;
  sku: string | null;
  name: string;
  unit: string;
  requested: number;
  offered: number;
  price: number;
  total: number;
  status: "OK" | "UNCLEAR" | "COUNTER";
  message: string;
  choices: string[];
  delivery: string;
};
export type Preview = {
  transcript: string;
  lines: Line[];
  total: number;
  reply: string;
  token: string;
  confirmable: boolean;
};
export type Receipt = { id: string; total: number };
export type Transcript = { text: string; mode: "live" | "replay" };
export type Measurement = {
  condition: string;
  clips: number;
  wer: number;
  accuracy: number;
  latency_ms: number;
};
export type Report = {
  measurements: Measurement[];
  credit_cost: number | null;
};
export const money = (paise: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
    minimumFractionDigits: 0,
  }).format(paise / 100);
