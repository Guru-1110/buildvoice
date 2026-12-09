import type {
  Health,
  Inventory,
  Preview,
  Receipt,
  Report,
  Transcript,
} from "../types";
const host = import.meta.env.VITE_API_HOST;
const base = host ? "https://" + host : "";
async function request(path: string, options?: RequestInit) {
  const response = await fetch(base + "/api/" + path, {
    ...options,
    signal: AbortSignal.timeout(90000),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      body?.error?.message ||
        "The desk is waking up or temporarily unavailable. Please retry.",
    );
  }
  return response;
}
const json = (data: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});
async function get<T>(path: string, options?: RequestInit): Promise<T> {
  return (await request(path, options)).json();
}
export const api = {
  health: () => get<Health>("health"),
  stock: () => get<Inventory>("stock"),
  bench: () => get<Report>("bench"),
  preview: (customer_id: number, text: string) =>
    get<Preview>("orders/preview", json({ customer_id, text })),
  confirm: (token: string) => get<Receipt>("orders/confirm", json({ token })),
  transcribe: (audio: Blob) =>
    get<Transcript>("voice/transcribe", { method: "POST", body: audio }),
  example: (name: string) =>
    get<Transcript>("voice/examples/" + encodeURIComponent(name)),
  async reply(token: string) {
    const response = await request("voice/reply", json({ token }));
    return {
      blob: await response.blob(),
      mode: response.headers.get("X-Speech-Mode"),
    };
  },
};
