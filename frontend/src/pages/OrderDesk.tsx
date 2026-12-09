import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  Box,
  CheckCircle2,
  ChevronDown,
  ClipboardPenLine,
  Package,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import VoiceCapture from "../components/VoiceCapture";
import Review from "../components/Review";
import {
  money,
  type Health,
  type Inventory,
  type Preview,
  type Receipt,
} from "../types";
const samples = [
  ["Cement", "3 bags PPC cement"],
  ["TMT steel", "2 rods 12 mm TMT steel"],
  ["M-sand", "arai load M-sand"],
];
export default function OrderDesk({
  stock,
  health,
  refresh,
  openStock,
}: {
  stock: Inventory | null;
  health: Health | null;
  refresh: () => Promise<void>;
  openStock: () => void;
}) {
  const [customer, setCustomer] = useState(1),
    [text, setText] = useState(""),
    [review, setReview] = useState<Preview | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [replay, setReplay] = useState(false);
  const account = stock?.customers.find((c) => c.id === customer);
  function edit(v: string) {
    setText(v);
    setReview(null);
    setReceipt(null);
    setError("");
    setReplay(false);
  }
  async function preview() {
    setBusy(true);
    setError("");
    setReceipt(null);
    try {
      const r = await api.preview(customer, text);
      setText(r.transcript);
      setReview(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to review order.");
    } finally {
      setBusy(false);
    }
  }
  async function confirm() {
    if (!review) return;
    setBusy(true);
    setError("");
    try {
      const r = await api.confirm(review.token);
      setReceipt(r);
      setReview(null);
      setText("");
      setReplay(false);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to confirm.");
    } finally {
      setBusy(false);
    }
  }
  function choose(i: number, name: string) {
    if (!review) return;
    const p = stock?.products.find((p) => p.name === name);
    edit(
      review.lines
        .map((l, j) =>
          j === i && p && l.requested > 0
            ? [l.requested, p.unit, name, l.delivery].filter(Boolean).join(" ")
            : j === i
              ? name
              : l.source,
        )
        .join("\n"),
    );
  }
  const previewProducts = ["CEM-PPC", "STL-12", "AGG-MS", "BRK-RED"].flatMap(
    (id) => stock?.products.filter((p) => p.sku === id) ?? [],
  );
  return (
    <div className="layout">
      <div className="stack">
        <VoiceCapture
          health={health}
          disabled={busy}
          onText={(v) => {
            edit(v.text);
            setReplay(v.mode === "replay");
          }}
        />
        <form
          className="card entry"
          onSubmit={(e) => {
            e.preventDefault();
            void preview();
          }}
        >
          <div className="card-heading">
            <span className="section-icon">
              <ClipboardPenLine size={19} />
            </span>
            <h2>Order entry</h2>
          </div>
          <label htmlFor="order">
            Order details {replay && <span className="pill">Replay</span>}
          </label>
          <textarea
            id="order"
            maxLength={1000}
            disabled={busy}
            value={text}
            onChange={(e) => edit(e.target.value)}
            placeholder="e.g. 3 bags PPC cement and 2 rods 12 mm TMT steel"
          />
          <div className="samples">
            <span>Try a sample</span>
            {samples.map(([name, value]) => (
              <button
                type="button"
                disabled={busy}
                key={name}
                onClick={() => edit(value)}
              >
                {name}
              </button>
            ))}
          </div>
          <div className="form-foot">
            <small>Stock and credit are checked on review.</small>
            <button
              className="primary"
              disabled={busy || !account || !text.trim()}
            >
              {busy ? "Working…" : "Review order"}
              <ArrowRight size={17} />
            </button>
          </div>
        </form>
        {error && (
          <div className="notice" role="alert">
            {error}
          </div>
        )}
        {review && (
          <Review
            key={review.token}
            review={review}
            health={health}
            busy={busy}
            onConfirm={confirm}
            onChoose={choose}
          />
        )}
        {receipt && (
          <section className="card receipt" role="status">
            <CheckCircle2 />
            <h2>Order confirmed</h2>
            <p>
              {money(receipt.total)} · Receipt{" "}
              {receipt.id.slice(0, 8).toUpperCase()}
            </p>
          </section>
        )}
      </div>
      <aside className="stack">
        <section className="card customer">
          <div className="card-heading">
            <span className="section-icon mint">
              <Users size={19} />
            </span>
            <h2>Customer account</h2>
          </div>
          <label htmlFor="customer">Sample customer</label>
          <div className="select-wrap">
            <select
              id="customer"
              disabled={busy || !stock}
              value={customer}
              onChange={(e) => {
                setCustomer(Number(e.target.value));
                edit(text);
              }}
            >
              {!stock && <option value="1">Loading customers…</option>}
              {stock?.customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <ChevronDown size={16} />
          </div>
          <div className="balance">
            <span>
              <i /> Available credit
            </span>
            <strong>{account ? money(account.available) : "—"}</strong>
          </div>
        </section>
        <section className="card glance">
          <div className="card-heading">
            <span className="section-icon tan">
              <Package size={19} />
            </span>
            <h2>Stock at a glance</h2>
          </div>
          {previewProducts.map((p) => (
            <div className="stock-row" key={p.sku}>
              <span className="box-icon">
                <Box size={17} />
              </span>
              <div>
                <strong>{p.name}</strong>
                <small>{p.sku}</small>
              </div>
              <b>
                {p.stock} <small>{p.unit}</small>
              </b>
            </div>
          ))}
          <button className="link" onClick={openStock}>
            View stock panel <ArrowUpRight size={16} />
          </button>
        </section>
      </aside>
    </div>
  );
}
