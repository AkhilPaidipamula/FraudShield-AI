"use client";
import { useState, useEffect } from "react";
import { ArrowRight, FileUp, ScanLine, Shuffle } from "lucide-react";
import { api, fmt, Row, names, label } from "../lib/api";
import {
  Card,
  Stats,
  Contributions,
  Tag,
  Notice,
  Table,
  Matrix,
  Pdf,
  useData,
} from "./Shared";
import { Button } from "./ui/button";
export function Single() {
  const [fields, F] = useState<Record<string, string>>({}),
    [source, S] = useState(""),
    [tid, I] = useState(""),
    [result, R] = useState<Row | null>(null),
    [err, E] = useState(""),
    [busy, B] = useState(false);
  const clear = () => {
    F({});
    S("");
    I("");
    R(null);
    E("");
  };
  async function sample(name: string) {
    B(true);
    E("");
    try {
      const d = await api("testing/samples/" + name);
      const row =
        d.preview[
          name === "mixed_test"
            ? Math.floor(Math.random() * d.preview.length)
            : 0
        ];
      F(Object.fromEntries(names.map((k) => [k, String(row[k])])));
      I(row.transaction_id);
      S(name);
      R(null);
    } catch (e: any) {
      E(e.message);
    } finally {
      B(false);
    }
  }
  async function run(e: React.FormEvent) {
    e.preventDefault();
    if (
      names.some(
        (k) =>
          fields[k] == null ||
          fields[k].trim() === "" ||
          !Number.isFinite(Number(fields[k])),
      )
    ) {
      E("Enter all 30 numerical features or load a held-out transaction.");
      return;
    }
    B(true);
    E("");
    R(null);
    try {
      R(
        await api("predict/single", "POST", {
          features: Object.fromEntries(
            names.map((k) => [k, Number(fields[k])]),
          ),
          transaction_id: tid || null,
          sample: source || null,
        }),
      );
    } catch (x: any) {
      E(x.message);
    } finally {
      B(false);
    }
  }
  function input(k: string) {
    return (
      <label key={k}>
        {k}
        <input
          type="number"
          step="any"
          min={["Amount", "Time"].includes(k) ? 0 : undefined}
          value={fields[k] ?? ""}
          onChange={(e) => {
            F({ ...fields, [k]: e.target.value });
            S("");
            I("");
            R(null);
          }}
        />
      </label>
    );
  }
  return (
    <>
      <Card
        title="Load an unseen transaction"
        extra={<span className="badge">Held-out data</span>}
      >
        <p className="hint">
          Choose a real test row to populate the inputs. Its recorded outcome
          appears after analysis.
        </p>
        <div className="actions">
          {[
            ["Legitimate sample", "legitimate_test"],
            ["Fraud sample", "fraud_test"],
            ["Random unseen", "mixed_test"],
          ].map(([t, n]) => (
            <Button
              key={n}
              variant="secondary"
              disabled={busy}
              onClick={() => sample(n)}
            >
              {n === "mixed_test" && <Shuffle size={15} />} {t}
            </Button>
          ))}
          <Button variant="ghost" onClick={clear}>
            Clear
          </Button>
        </div>
      </Card>
      <div className="twocol">
        <Card title="Transaction inputs">
          <form onSubmit={run}>
            <div className="fieldgrid">{["Time", "Amount"].map(input)}</div>
            <details>
              <summary>Advanced numerical features · V1–V28</summary>
              <div className="fieldgrid three">
                {names.slice(1, -1).map(input)}
              </div>
            </details>
            {tid && <small>Transaction {tid}</small>}
            <Button disabled={busy}>
              <ScanLine size={16} />
              {busy ? "Analyzing…" : "Analyze transaction"}
            </Button>
          </form>
          <Notice error={err} />
        </Card>
        <Card title="Review decision">
          {result ? (
            <>
              <div
                className="gauge"
                style={{
                  background:
                    "conic-gradient(var(--mint) " +
                    result.score +
                    "%, var(--line) 0)",
                }}
              >
                <strong>
                  {fmt(result.score, 2)}
                  <small>/100</small>
                </strong>
              </div>
              <h3>
                {label(result.predicted)} <Tag risk={result.risk} />
              </h3>
              <p>
                {result.predicted
                  ? "Suggested action: queue for analyst review."
                  : "Suggested action: retain for routine monitoring."}
              </p>
              <small>
                {result.transaction_id} · {fmt(result.duration_ms, 3)} ms ·{" "}
                {result.version}
                <br />
                Decision cutoff {fmt(result.threshold * 100, 3)} / 100 ·{" "}
                {result.created}
              </small>
              {result.actual != null && (
                <p className="callout">
                  Recorded label: {result.actual ? "Fraud" : "Legitimate"} ·{" "}
                  {result.actual === result.predicted
                    ? "Correct prediction"
                    : "Incorrect prediction"}
                </p>
              )}
              <Pdf kind="transaction" id={result.id} />
            </>
          ) : (
            <div className="empty">
              <ScanLine />
              <p>Analyze a transaction to see its score and review decision.</p>
            </div>
          )}
        </Card>
      </div>
      {result && (
        <Card title="Why this transaction received its score">
          <Contributions exp={result.explanation} />
          <Pdf kind="explanation" id={result.id} />
        </Card>
      )}
    </>
  );
}
function HistoryGrid({
  batchId,
  initial = "",
}: {
  batchId?: number;
  initial?: string;
}) {
  const [q, Q] = useState(initial),
    [risk, K] = useState(""),
    [since, A] = useState(""),
    [until, Z] = useState(""),
    [sort, S] = useState("id"),
    [asc, U] = useState(false),
    [page, P] = useState(1),
    [detail, D] = useState<Row | null>(null),
    [err, E] = useState("");
  const filter = new URLSearchParams({
    q,
    risk,
    since,
    until,
    ...(batchId ? { batch_id: String(batchId) } : {}),
  });
  const { data, error } = useData(
    "predictions/history?" +
      filter +
      "&size=15&page=" +
      page +
      "&sort=" +
      sort +
      "&ascending=" +
      asc,
  );
  useEffect(() => {
    P(1);
    D(null);
  }, [batchId, q, risk, since, until, sort, asc]);
  async function open(id: number) {
    try {
      D(await api("predictions/" + id));
      E("");
    } catch (e: any) {
      E(e.message);
    }
  }
  return (
    <Card
      title={batchId ? "Batch results" : "Prediction records"}
      extra={
        <a
          className="link"
          href={"/api/reports/history.csv?" + filter}
          download
        >
          Export CSV ↓
        </a>
      }
    >
      <div className="filters">
        <label>
          Transaction ID
          <input
            value={q}
            onChange={(e) => Q(e.target.value)}
            placeholder="Search ID"
          />
        </label>
        <label>
          Risk
          <select value={risk} onChange={(e) => K(e.target.value)}>
            {["", "Low", "Medium", "High", "Critical"].map((x) => (
              <option key={x} value={x}>
                {x || "All levels"}
              </option>
            ))}
          </select>
        </label>
        <label>
          From
          <input
            type="date"
            value={since}
            onChange={(e) => A(e.target.value)}
          />
        </label>
        <label>
          Through
          <input
            type="date"
            value={until}
            onChange={(e) => Z(e.target.value)}
          />
        </label>
        <label>
          Order by
          <select value={sort} onChange={(e) => S(e.target.value)}>
            {["id", "score", "amount", "transaction_id"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <button className="button secondary" onClick={() => U(!asc)}>
          {asc ? "Ascending ↑" : "Descending ↓"}
        </button>
      </div>
      <Notice error={err || error} />
      {data && (
        <>
          <div className="scrolltable">
            <table>
              <thead>
                <tr>
                  {[
                    "Transaction",
                    "Amount",
                    "Decision",
                    "Actual",
                    "Score / 100",
                    "Risk",
                    "Model",
                    "Scored at (UTC)",
                  ].map((t) => (
                    <th key={t}>{t}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r: Row) => (
                  <tr key={r.id}>
                    <td>
                      <button className="link" onClick={() => open(r.id)}>
                        {r.transaction_id}
                      </button>
                    </td>
                    <td>{fmt(r.amount, 2)}</td>
                    <td>{label(r.predicted)}</td>
                    <td>
                      {r.actual == null
                        ? "—"
                        : r.actual
                          ? "Fraud"
                          : "Legitimate"}
                    </td>
                    <td>{fmt(r.score, 2)}</td>
                    <td>
                      <Tag risk={r.risk} />
                    </td>
                    <td>{r.version}</td>
                    <td>{r.created.slice(0, 19).replace("T", " ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!data.total && (
            <p className="empty">No transactions match these filters.</p>
          )}
          <div className="pager">
            <small>
              {fmt(data.total)} records · Page {page} of{" "}
              {Math.max(1, Math.ceil(data.total / 15))}
            </small>
            <button disabled={page === 1} onClick={() => P(page - 1)}>
              Previous
            </button>
            <button
              disabled={page * 15 >= data.total}
              onClick={() => P(page + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
      {detail && (
        <details open>
          <summary>Prediction {detail.transaction_id}</summary>
          <p>
            {label(detail.predicted)} · {detail.risk} risk ·{" "}
            {fmt(detail.duration_ms, 3)} ms
          </p>
          <div className="actions">
            <Pdf kind="transaction" id={detail.id} />
            <a className="link" href={"/explainability?id=" + detail.id}>
              Inspect explanation →
            </a>
          </div>
        </details>
      )}
    </Card>
  );
}
export function History() {
  const [initial, U] = useState<string | null>(null);
  useEffect(() => U(new URLSearchParams(location.search).get("q") || ""), []);
  return initial === null ? null : <HistoryGrid initial={initial} />;
}
export function Batch({ lab = false }: { lab?: boolean }) {
  const [file, F] = useState<File | null>(null),
    [peek, V] = useState(""),
    [sample, S] = useState("mixed_test"),
    [out, R] = useState<Row | null>(null),
    [busy, B] = useState(false),
    [err, E] = useState("");
  const list = useData(lab ? "testing/samples" : ""),
    preview = useData(lab ? "testing/samples/" + sample : "");
  function choose(f: File | undefined) {
    R(null);
    E("");
    F(null);
    V("");
    if (!f) return;
    if (f.size > 16 * 1024 * 1024) {
      E("Choose a CSV under 16 MiB.");
      return;
    }
    F(f);
    f.slice(0, 2800)
      .text()
      .then((t) => V(t.split("\n").slice(0, 3).join("\n")));
  }
  async function run() {
    B(true);
    E("");
    R(null);
    try {
      if (lab) R(await api("testing/evaluate", "POST", { sample }));
      else if (file) {
        const d = new FormData();
        d.append("file", file);
        R(await api("predict/batch", "POST", d));
      }
    } catch (e: any) {
      E(e.message);
    } finally {
      B(false);
    }
  }
  return (
    <>
      <Card
        title={lab ? "Run a held-out test" : "Upload transactions"}
        extra={
          <span className="badge">
            {lab ? "Testing laboratory" : "CSV input"}
          </span>
        }
      >
        {lab ? (
          <>
            <label>
              Testing dataset
              <select
                value={sample}
                onChange={(e) => {
                  S(e.target.value);
                  R(null);
                  E("");
                }}
              >
                {(list.data || ["mixed_test"]).map((n: string) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <p className="hint">
              Curated demonstrations use real held-out rows. Official metrics
              use the entire test partition.
            </p>
            {preview.data && (
              <>
                <small>{preview.data.rows ?? "Unknown"} input rows</small>
                <Table
                  rows={preview.data.preview}
                  columns={["transaction_id", "Time", "Amount", "V1", "V2"].map(
                    (n) => [n, n],
                  )}
                />
              </>
            )}
          </>
        ) : (
          <>
            <label
              className="drop"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                choose(e.dataTransfer.files[0]);
              }}
            >
              <FileUp size={30} />
              <b>{file ? file.name : "Choose a CSV or drop it here"}</b>
              <span>
                30 numerical features · optional transaction_id · up to 20,000
                rows / 16 MiB
              </span>
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => choose(e.target.files?.[0])}
              />
            </label>
            {peek && (
              <details>
                <summary>Preview uploaded rows</summary>
                <pre>{peek}</pre>
              </details>
            )}
          </>
        )}
        <Button disabled={busy || (!file && !lab)} onClick={run}>
          {busy
            ? "Processing transactions…"
            : lab
              ? "Run test"
              : "Analyze batch"}
          <ArrowRight size={15} />
        </Button>
        {busy && <progress aria-label="Processing transactions" />}
        <Notice error={err || list.error || preview.error} />
      </Card>
      {out && (
        <>
          <Stats
            items={[
              ["Transactions", fmt(out.total)],
              ["Flagged", fmt(out.flagged)],
              ["Legitimate", fmt(out.legitimate)],
              ["Flagged value", fmt(out.flagged_value, 2)],
            ]}
          />
          <Card title="Batch summary">
            <p>
              {Object.entries(out.distribution)
                .map(([k, v]) => k + ": " + v)
                .join(" · ")}{" "}
              · Completed in {fmt(out.duration_s, 2)} s
            </p>
            <Pdf kind={lab ? "testing" : "batch"} id={out.batch_id} />
          </Card>
          {out.evaluation && (
            <Card title="Recorded outcomes">
              <Matrix m={out.evaluation} />
              <p>
                {out.evaluation.correct} correct predictions ·{" "}
                {out.evaluation.incorrect} incorrect predictions
              </p>
            </Card>
          )}
          <HistoryGrid batchId={out.batch_id} />
        </>
      )}
    </>
  );
}
