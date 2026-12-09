import { useEffect, useRef, useState } from "react";
import { AudioLines, Mic, Square, Upload } from "lucide-react";
import { api } from "../api/client";
import { recordWav } from "../api/record";
import type { Health, Transcript } from "../types";
const bars = Array.from(
  { length: 53 },
  (_, i) => 9 + Math.abs(Math.sin(i * 1.84) * Math.cos(i / 8)) * 57,
);
export default function VoiceCapture({
  health,
  onText,
  disabled,
}: {
  health: Health | null;
  onText: (v: Transcript) => void;
  disabled: boolean;
}) {
  const [recording, setRecording] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const stop = useRef<((discard?: boolean) => void) | null>(null),
    alive = useRef(true),
    file = useRef<HTMLInputElement>(null);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      stop.current?.(true);
    };
  }, []);
  const enabled = health?.speech === "live";
  async function submit(blob: Blob) {
    setError("");
    setBusy(true);
    try {
      if (blob.size > 5000000)
        throw new Error("Choose a recording under 5 MB.");
      const text = await api.transcribe(blob);
      if (alive.current) onText(text);
    } catch (e) {
      if (alive.current)
        setError(e instanceof Error ? e.message : "Recording failed.");
    } finally {
      if (alive.current) setBusy(false);
    }
  }
  async function start() {
    setError("");
    setBusy(true);
    try {
      const end = await recordWav((blob) => {
        setRecording(false);
        void submit(blob);
      });
      if (!alive.current) {
        end(true);
        return;
      }
      stop.current = end;
      setRecording(true);
    } catch {
      setError(
        "Microphone unavailable. Check browser permissions, upload a file, or type below.",
      );
    } finally {
      if (alive.current) setBusy(false);
    }
  }
  return (
    <section className={"voice-card " + (recording ? "recording" : "")}>
      <div className="wave" aria-hidden="true">
        {bars.map((h, i) => (
          <i
            key={i}
            style={{ height: h + "%", animationDelay: i * 0.035 + "s" }}
          />
        ))}
      </div>
      <div className="voice-head">
        <AudioLines size={18} /> VOICE INPUT
      </div>
      <h2>Speak your order</h2>
      <p>
        {recording
          ? "Listening… recording stops at 29.5 seconds."
          : busy
            ? "Processing your voice note…"
            : enabled
              ? "Record a short voice note in Tamil or Tanglish."
              : health?.speech === "replay"
                ? "Replay mode · Choose a recorded example below."
                : "Live voice is unavailable. You can type your order below."}
      </p>
      <div className="voice-buttons">
        <button
          className="record"
          disabled={!enabled || busy || disabled}
          onClick={() => (recording ? stop.current?.() : void start())}
        >
          {recording ? <Square size={16} /> : <Mic size={16} />}{" "}
          {recording ? "Stop recording" : "Record voice"}
        </button>
        <button
          className="upload"
          disabled={!enabled || busy || recording || disabled}
          onClick={() => file.current?.click()}
        >
          <Upload size={15} /> Upload audio
        </button>
        <input
          hidden
          ref={file}
          type="file"
          accept=".wav,.mp3,.ogg,audio/wav,audio/mpeg,audio/ogg"
          onChange={(e) => {
            const selected = e.target.files?.[0];
            if (selected) void submit(selected);
            e.target.value = "";
          }}
        />
      </div>
      {health?.examples.map((name) => (
        <button
          className="upload"
          key={name}
          disabled={disabled || busy}
          onClick={async () => {
            try {
              onText(await api.example(name));
            } catch {
              setError("Example unavailable.");
            }
          }}
        >
          Replay {name.replace("sample-", "")}
        </button>
      ))}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
