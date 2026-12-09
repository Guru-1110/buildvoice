import { useEffect, useState } from "react";
import { Check, CheckCheck, Volume2 } from "lucide-react";
import { money, type Health, type Preview } from "../types";
import { api } from "../api/client";
export default function Review({
  review,
  health,
  busy,
  onConfirm,
  onChoose,
}: {
  review: Preview;
  health: Health | null;
  busy: boolean;
  onConfirm: () => void;
  onChoose: (i: number, name: string) => void;
}) {
  const [audio, setAudio] = useState(""),
    [error, setError] = useState(""),
    [speaking, setSpeaking] = useState(false),
    [replay, setReplay] = useState(false);
  useEffect(
    () => () => {
      if (audio) URL.revokeObjectURL(audio);
    },
    [audio],
  );
  async function listen() {
    setError("");
    setSpeaking(true);
    try {
      const r = await api.reply(review.token);
      setReplay(r.mode === "replay");
      setAudio(URL.createObjectURL(r.blob));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Audio unavailable.");
    } finally {
      setSpeaking(false);
    }
  }
  return (
    <section className="card review" aria-label="Order review">
      <div className="section-icon">
        <CheckCheck size={18} />
      </div>
      <h2>Review order</h2>
      {review.lines.map((line, i) => (
        <div className="review-line" key={i}>
          <div className="between">
            <strong>{line.name}</strong>
            <span className={"pill " + line.status.toLowerCase()}>
              {line.status === "OK"
                ? "Ready"
                : line.status === "COUNTER"
                  ? "Counter-offer"
                  : "Clarify"}
            </span>
          </div>
          {line.sku && (
            <p>
              {line.offered} of {line.requested} {line.unit} ·{" "}
              {money(line.price)} each · {money(line.total)}{" "}
              {line.delivery && " · " + line.delivery}
            </p>
          )}
          {line.status !== "OK" && <small>{line.message}</small>}
          <div className="choices">
            {line.choices.map((n) => (
              <button key={n} disabled={busy} onClick={() => onChoose(i, n)}>
                {n}
              </button>
            ))}
          </div>
        </div>
      ))}
      <div className="between subtotal">
        <strong>Offered total</strong>
        <strong>{money(review.total)}</strong>
      </div>
      <p lang="ta">{review.reply}</p>
      {health?.speech !== "unavailable" && (
        <button className="link" onClick={listen} disabled={speaking}>
          {<Volume2 size={16} />}{" "}
          {speaking ? "Preparing audio…" : "Listen in Tamil"}
        </button>
      )}
      {audio && (
        <div>
          {replay && <span className="pill">Replay</span>}
          <audio controls autoPlay src={audio} />
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      <button
        className="primary"
        onClick={onConfirm}
        disabled={busy || !review.confirmable}
      >
        <Check size={16} />
        {review.lines.some((l) => l.status === "COUNTER")
          ? "Accept and confirm offer"
          : "Confirm order"}
      </button>
    </section>
  );
}
