"use client";
import { animate, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";
import { api, fmt, Row } from "../lib/api";
export function useData(path: string, refresh = 0) {
  const [data, D] = useState<any>(null),
    [error, E] = useState("");
  useEffect(() => {
    let active = true;
    D(null);
    E("");
    if (path)
      api(path)
        .then((x) => {
          if (active) D(x);
        })
        .catch((e) => {
          if (active) E(e.message);
        });
    return () => {
      active = false;
    };
  }, [path, refresh]);
  return { data, error };
}
export function Notice({ error }: { error: string }) {
  return error ? (
    <p className="error" role="alert">
      {error}
    </p>
  ) : null;
}
export function Wait({ error = "" }: { error?: string }) {
  return error ? (
    <Notice error={error} />
  ) : (
    <div className="loading" role="status">
      Loading workspace data…
    </div>
  );
}
export function Tag({ risk }: { risk: string }) {
  return (
    <span className={"tag r" + risk}>
      <i />
      {risk} risk
    </span>
  );
}
export function Card({
  title,
  children,
  extra,
}: {
  title: string;
  children: React.ReactNode;
  extra?: React.ReactNode;
}) {
  return (
    <section className="card">
      <div className="cardhead">
        <h2>{title}</h2>
        {extra}
      </div>
      {children}
    </section>
  );
}
function Counter({ value }: { value: string | number }) {
  const reduce = useReducedMotion(),
    [display, setDisplay] = useState(String(value));
  useEffect(() => {
    const original = String(value),
      match = original.match(/^([0-9,]+(?:\.([0-9]+))?)(%| ms)?$/);
    if (!match || reduce) {
      setDisplay(original);
      return;
    }
    const places = match[2]?.length || 0,
      suffix = match[3] || "";
    const control = animate(0, Number(match[1].replaceAll(",", "")), {
      duration: 0.35,
      onUpdate: (n) => setDisplay(fmt(n, places) + suffix),
    });
    return () => control.stop();
  }, [value, reduce]);
  return <strong>{display}</strong>;
}
export function Stats({
  items,
}: {
  items: [string, string | number, string?][];
}) {
  return (
    <div className="stats">
      {items.map(([k, v, n]) => (
        <div className="stat" key={k}>
          <span>{k}</span>
          <Counter value={v} />
          {n && <small>{n}</small>}
        </div>
      ))}
    </div>
  );
}
export function Contributions({ exp }: { exp: Row }) {
  const max = Math.max(
    ...exp.contributions.map((v: Row) => Math.abs(v.shap)),
    0.001,
  );
  const terms = [
    ...exp.contributions.slice(0, 8),
    {
      feature: "Other 22",
      shap: exp.contributions
        .slice(8)
        .reduce((sum: number, r: Row) => sum + r.shap, 0),
    },
  ];
  let running = exp.base;
  const steps: Row[] = terms.map((r: Row) => {
    const start = running;
    running += r.shap;
    return { ...r, start, end: running };
  });
  const low = Math.min(exp.base, ...steps.map((r) => r.end)),
    high = Math.max(exp.base, ...steps.map((r) => r.end)),
    span = high - low || 1;
  return (
    <div>
      <p className="hint">
        Positive values push the base classifier toward fraud. Negative values
        push it toward legitimate. Units are the classifier’s output before
        calibration.
      </p>
      {exp.contributions.slice(0, 8).map((r: Row) => (
        <div className="contrib" key={r.feature}>
          <b>{r.feature}</b>
          <span>
            <i
              style={{
                width: (Math.abs(r.shap) / max) * 100 + "%",
                background: r.shap > 0 ? "var(--warm)" : "var(--mint)",
              }}
            />
          </span>
          <code>
            {r.shap > 0 ? "+" : ""}
            {fmt(r.shap, 3)}
          </code>
        </div>
      ))}
      <small>
        Base {fmt(exp.base, 3)} · Output after all 30 contributions{" "}
        {fmt(exp.output, 3)}
      </small>
      <details>
        <summary>Individual SHAP waterfall</summary>
        <p className="hint">
          Starting at the base output, each bar shows the change from the
          previous total. The last row combines the remaining features.
        </p>
        {steps.map((r) => (
          <div className="waterfall" key={r.feature}>
            <b>{r.feature}</b>
            <span>
              <i
                style={{
                  left: ((Math.min(r.start, r.end) - low) / span) * 100 + "%",
                  width: Math.max(0.3, (Math.abs(r.shap) / span) * 100) + "%",
                  background: r.shap > 0 ? "var(--warm)" : "var(--mint)",
                }}
              />
            </span>
            <code>{fmt(r.end, 3)}</code>
          </div>
        ))}
      </details>
    </div>
  );
}
export function Table({
  rows,
  columns,
}: {
  rows: Row[];
  columns: [string, string][];
}) {
  return (
    <div className="scrolltable">
      <table>
        <thead>
          <tr>
            {columns.map(([k, t]) => (
              <th key={k}>{t}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={r.id || i}>
              {columns.map(([k]) => (
                <td key={k}>
                  {k === "risk" ? (
                    <Tag risk={r[k]} />
                  ) : r[k] == null ? (
                    "—"
                  ) : typeof r[k] === "number" && !Number.isInteger(r[k]) ? (
                    fmt(r[k], 3)
                  ) : (
                    String(r[k])
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p className="empty">No matching transactions.</p>}
    </div>
  );
}
export function Pdf({
  kind,
  id,
  title,
}: {
  kind: string;
  id?: number;
  title?: string;
}) {
  return (
    <a
      className="button secondary"
      href={"/api/reports/" + kind + ".pdf" + (id ? "?id=" + id : "")}
      download
    >
      {title || "Download PDF"} ↓
    </a>
  );
}
export function Matrix({ m }: { m: Row }) {
  return (
    <div>
      <div className="matrix">
        {[
          ["Legitimate cleared", "tn"],
          ["False alerts", "fp"],
          ["Missed frauds", "fn"],
          ["Frauds detected", "tp"],
        ].map(([n, k]) => (
          <div className={k === "fn" || k === "fp" ? "bad" : ""} key={k}>
            <span>{n}</span>
            <strong>{fmt(m[k])}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}
