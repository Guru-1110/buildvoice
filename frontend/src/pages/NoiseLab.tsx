import { useEffect, useState } from "react";
import { AudioLines } from "lucide-react";
import { api } from "../api/client";
import type { Report } from "../types";
export default function NoiseLab() {
  const [report, setReport] = useState<Report | null>(null),
    [error, setError] = useState("");
  useEffect(() => {
    api
      .bench()
      .then(setReport)
      .catch(() => setError("The report could not be loaded."));
  }, []);
  return (
    <section className="card lab">
      <div className="card-heading">
        <span className="section-icon mint">
          <AudioLines size={19} />
        </span>
        <h2>Speech benchmark</h2>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : !report ? (
        <p>Loading measurements…</p>
      ) : (
        <>
          {!report.measurements.length ? (
            <p>
              Speech accuracy and latency are not measured. Results appear after
              a labeled audio run.
            </p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    {[
                      "Condition",
                      "Clips",
                      "Word error rate",
                      "Order accuracy",
                      "Mean latency",
                    ].map((t) => (
                      <th key={t}>{t}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {report.measurements.map((m) => (
                    <tr key={m.condition}>
                      <td>{m.condition}</td>
                      <td>{m.clips}</td>
                      <td>{(m.wer * 100).toFixed(1)}%</td>
                      <td>{(m.accuracy * 100).toFixed(1)}%</td>
                      <td>{Math.round(m.latency_ms)} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="between subtotal">
            <span>Measured credit cost</span>
            <strong>{report.credit_cost ?? "Not measured"}</strong>
          </div>
        </>
      )}
    </section>
  );
}
