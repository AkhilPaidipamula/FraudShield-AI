"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  RefreshCw,
  ScanLine,
  Activity,
  FlaskConical,
} from "lucide-react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { api, fmt, Row } from "../lib/api";
import {
  Card,
  Stats,
  Tag,
  Notice,
  Wait,
  Table,
  Matrix,
  Contributions,
  Pdf,
  useData,
} from "./Shared";
import { Button } from "./ui/button";
function Bars({ data }: { data: Record<string, number> }) {
  return Object.keys(data).length ? (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={Object.entries(data).map(([name, value]) => ({ name, value }))}
        >
          <CartesianGrid vertical={false} stroke="var(--line)" />
          <XAxis dataKey="name" stroke="var(--muted)" fontSize={11} />
          <YAxis stroke="var(--muted)" width={40} fontSize={11} />
          <Tooltip />
          <Bar dataKey="value" fill="#41bba1" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  ) : (
    <p className="empty">Scored transactions will appear here.</p>
  );
}
export function Overview({ user }: { user: Row }) {
  const [rev, R] = useState(0),
    [since, A] = useState(""),
    [until, Z] = useState(""),
    [risk, K] = useState(""),
    [q, Q] = useState("");
  const res = useData(
      "analytics/overview?" + new URLSearchParams({ since, until, risk, q }),
      rev,
    ),
    m = useData("models/metrics"),
    v = useData("models/version"),
    d = res.data;
  return (
    <>
      <section className="overviewbanner">
        <div>
          <span className="eyebrow">
            <i /> LOCAL MODEL WORKSPACE
          </span>
          <h2>Transaction intelligence</h2>
          <p>Review model flags and trace the evidence behind each decision.</p>
          <div className="actions">
            {user.role !== "viewer" && (
              <Button asChild>
                <Link href="/single-detection">
                  Analyze transaction <ArrowUpRight size={16} />
                </Link>
              </Button>
            )}
            <Link className="bannerlink" href="/model-performance">
              View model performance →
            </Link>
          </div>
        </div>
        <div className="radar" aria-hidden>
          <i />
          <i />
          <i />
          <ScanLine size={40} />
        </div>
      </section>
      <div className="filters">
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
          Risk level
          <select value={risk} onChange={(e) => K(e.target.value)}>
            {["", "Low", "Medium", "High", "Critical"].map((x) => (
              <option key={x} value={x}>
                {x || "All levels"}
              </option>
            ))}
          </select>
        </label>
        <label>
          Transaction ID
          <input
            value={q}
            onChange={(e) => Q(e.target.value)}
            placeholder="Search ID"
          />
        </label>
        <button
          aria-label="Refresh overview"
          className="button secondary"
          onClick={() => R(rev + 1)}
        >
          <RefreshCw size={15} />
        </button>
      </div>
      {!d ? (
        <Wait error={res.error} />
      ) : (
        <>
          <Stats
            items={[
              ["Analyzed", fmt(d.total), "Your prediction history"],
              ["Flagged for review", fmt(d.flagged), "Predicted fraud"],
              ["Legitimate", fmt(d.legitimate), "Below the cutoff"],
              [
                "Flagged value",
                fmt(d.flagged_value, 2),
                "Dataset amount units",
              ],
            ]}
          />
          <div className="twocol">
            <Card title="Prediction activity" extra={<Activity size={17} />}>
              {d.trend.length ? (
                <div className="chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={d.trend}>
                      <CartesianGrid vertical={false} stroke="var(--line)" />
                      <XAxis
                        dataKey="date"
                        stroke="var(--muted)"
                        fontSize={11}
                      />
                      <YAxis stroke="var(--muted)" width={36} />
                      <Tooltip />
                      <Area
                        dataKey="total"
                        name="Analyzed"
                        stroke="#30bca4"
                        fill="#30bca422"
                        dot
                      />
                      <Area
                        dataKey="flagged"
                        name="Flagged"
                        stroke="#fa946a"
                        fill="transparent"
                        dot
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="empty">
                  Analyze a transaction to start your activity history.
                </p>
              )}
            </Card>
            <Card title="Risk distribution">
              <Bars data={d.risk} />
            </Card>
          </div>
          <div className="twocol">
            <Card title="Recent flagged transactions">
              <Table
                rows={d.recent}
                columns={[
                  ["transaction_id", "Transaction"],
                  ["amount", "Amount"],
                  ["risk", "Risk level"],
                ]}
              />
            </Card>
            <Card title="Amount distribution">
              <Bars data={d.amounts} />
            </Card>
          </div>
          <details>
            <summary>Review decisions and flagged value over time</summary>
            <div className="twocol">
              <Card title="Decisions">
                <Bars data={{ Flagged: d.flagged, Legitimate: d.legitimate }} />
              </Card>
              <Card title="Flagged value by scoring date">
                <Bars
                  data={Object.fromEntries(
                    d.trend.map((r: Row) => [r.date, r.value]),
                  )}
                />
              </Card>
            </div>
          </details>
          <Stats
            items={[
              ["Mean score", fmt(d.mean_score, 2), "Application history"],
              ["Mean inference", fmt(d.latency, 3) + " ms", "Per row"],
              [
                "Test recall",
                m.data ? fmt(m.data.recall * 100, 1) + "%" : "—",
                "Official holdout",
              ],
              ["Active version", v.data?.version || "—", "Saved artifact"],
            ]}
          />
        </>
      )}
    </>
  );
}
export function Performance() {
  const a = useData("models/metrics"),
    b = useData("models/comparison"),
    c = useData("models/version");
  if (!a.data || !b.data || !c.data)
    return <Wait error={a.error || b.error || c.error} />;
  const m = a.data;
  return (
    <>
      <div className="callout">
        <b>{c.data.name}</b> ranked highest among eligible classifiers on
        early-validation average precision. All cards below use {fmt(m.n)} final
        held-out transactions.
      </div>
      <Stats
        items={[
          [
            "Precision",
            fmt(m.precision * 100, 2) + "%",
            "Flagged rows that were fraud",
          ],
          ["Recall", fmt(m.recall * 100, 2) + "%", "Known frauds detected"],
          [
            "Average precision",
            fmt(m.average_precision, 4),
            "Ranking across cutoffs",
          ],
          ["F1", fmt(m.f1, 4), "Precision / recall balance"],
        ]}
      />
      <div className="twocol">
        <Card title="Official test confusion matrix">
          <Matrix m={m} />
        </Card>
        <Card title="Operating point">
          <p>
            Accuracy <b>{fmt(m.accuracy * 100, 3)}%</b> · ROC AUC{" "}
            <b>{fmt(m.roc_auc, 4)}</b>
          </p>
          <p>
            Review cutoff <b>{fmt(m.threshold * 100, 4)} / 100</b>
          </p>
          <p className="hint">
            The policy counts one missed fraud as ten false alerts. This
            illustrative cost was fixed on validation data.
          </p>
          <Pdf kind="model" />
        </Card>
      </div>
      <Card title="Test curves and calibration">
        <img
          src="/figures/test_performance.png"
          alt="Official test ROC, precision-recall, calibration and confusion matrix, plus validation threshold selection"
        />
      </Card>
      <Card title="Validation model comparison">
        <Table
          rows={b.data}
          columns={[
            ["model", "Model"],
            ["average_precision", "Avg. precision"],
            ["roc_auc", "ROC AUC"],
            ["recall", "Recall"],
            ["precision", "Precision"],
            ["train_seconds", "Train (s)"],
            ["ms_per_row", "ms / row"],
          ]}
        />
      </Card>
    </>
  );
}
export function Explain() {
  const global = useData("models/feature-importance"),
    recent = useData("predictions/history?size=100"),
    [id, I] = useState(""),
    [input, A] = useState("");
  const ex = useData(id ? "predictions/" + id + "/explanation" : "");
  useEffect(() => {
    const q = new URLSearchParams(location.search).get("id") || "";
    if (q) {
      I(q);
      A(q);
    }
  }, []);
  return (
    <>
      <Card title="Inspect a prediction">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            I(input);
          }}
        >
          <div className="filters">
            <label>
              Recent transaction
              <select
                value={id}
                onChange={(e) => {
                  I(e.target.value);
                  A(e.target.value);
                }}
              >
                <option value="">Choose a transaction</option>
                {(recent.data?.rows || []).map((r: Row) => (
                  <option key={r.id} value={r.id}>
                    {r.transaction_id} · #{r.id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Prediction ID
              <input
                type="number"
                min="1"
                value={input}
                onChange={(e) => A(e.target.value)}
              />
            </label>
            <Button disabled={!input}>Inspect</Button>
          </div>
        </form>
        <Notice error={ex.error || recent.error} />
        {ex.data && (
          <>
            <Contributions exp={ex.data} />
            <Pdf kind="explanation" id={Number(id)} />
          </>
        )}
      </Card>
      <div className="twocol">
        <Card title="Global feature importance">
          {global.data ? (
            <Table
              rows={global.data.slice(0, 10)}
              columns={[
                ["feature", "Feature"],
                ["mean_abs_shap", "Mean |SHAP|"],
              ]}
            />
          ) : (
            <Wait error={global.error} />
          )}
        </Card>
        <Card title="Training-sample SHAP summary">
          <img
            src="/figures/shap_beeswarm.png"
            alt="SHAP beeswarm for 256 training rows"
          />
          <p className="hint">
            Each dot is one transaction. Color represents the numerical feature
            value. The original meanings of V1–V28 are unavailable.
          </p>
        </Card>
      </div>
      <Card title="Held-out transaction waterfall">
        <img
          src="/figures/shap_waterfall.png"
          alt="Individual waterfall for the first fraud-labeled held-out transaction"
        />
      </Card>
    </>
  );
}
export function Monitoring() {
  const [rev, R] = useState(0),
    a = useData("models/drift", rev),
    s = useData("analytics/overview", rev),
    v = useData("models/version");
  if (!a.data || !s.data) return <Wait error={a.error || s.error} />;
  const d = a.data;
  return (
    <>
      <Stats
        items={[
          ["Model status", v.data ? "Available" : "Loading"],
          ["Prediction volume", fmt(s.data.total)],
          ["Mean latency", fmt(s.data.latency, 3) + " ms"],
          ["Request error rate", fmt(100 * d.error_rate, 2) + "%"],
        ]}
      />
      <Card
        title="Distribution monitoring"
        extra={
          <button className="link" onClick={() => R(rev + 1)}>
            Refresh ↻
          </button>
        }
      >
        <h3>{d.status}</h3>
        <p>
          {fmt(d.rows)} current-version predictions in the comparison window. At
          least {d.minimum} are required. The latest {fmt(d.window)} are
          compared with 4,000 training examples.
        </p>
        <p className="hint">
          Population Stability Index (PSI) ≥ 0.20 triggers review. Time measures
          elapsed seconds, so chronological changes are expected. Curated
          samples can also change the score distribution. Accuracy requires new
          labels.
        </p>
        {d.generated && (
          <small>
            {d.generated} · Risk score PSI{" "}
            {fmt(
              d.features.find((x: Row) => x.feature === "risk_score")?.psi,
              3,
            )}
          </small>
        )}
        {d.features.length > 0 && (
          <Table
            rows={d.features}
            columns={[
              ["feature", "Feature"],
              ["psi", "PSI"],
            ]}
          />
        )}
      </Card>
    </>
  );
}
export function Reports() {
  const hist = useData("predictions/history?size=1"),
    [id, I] = useState(""),
    [bid, B] = useState("");
  return (
    <>
      <div className="twocol">
        <Card title="Model evaluation">
          <p>Final holdout counts, metrics and threshold.</p>
          <Pdf kind="model" />
        </Card>
        <Card title="Risk distribution">
          <p>Risk levels in your prediction history.</p>
          <Pdf kind="risk" />
        </Card>
        <Card title="Transaction and explanation">
          <label>
            Prediction ID
            <input
              type="number"
              min="1"
              value={id}
              onChange={(e) => I(e.target.value)}
              placeholder={String(hist.data?.rows?.[0]?.id || "Enter ID")}
            />
          </label>
          {Number(id) > 0 && (
            <div className="actions">
              <Pdf kind="transaction" id={+id} />
              <Pdf kind="explanation" title="Explanation PDF" id={+id} />
            </div>
          )}
        </Card>
        <Card title="Batch and testing laboratory">
          <label>
            Batch ID
            <input
              type="number"
              min="1"
              value={bid}
              onChange={(e) => B(e.target.value)}
            />
          </label>
          {Number(bid) > 0 && (
            <div className="actions">
              <Pdf kind="batch" id={+bid} />
              <Pdf kind="testing" id={+bid} title="Test report" />
              <a
                href={"/api/reports/history.csv?batch_id=" + bid}
                className="link"
              >
                Results CSV ↓
              </a>
            </div>
          )}
        </Card>
      </div>
      <Card title="Prediction history">
        <a
          className="button secondary"
          href="/api/reports/history.csv"
          download
        >
          Download all my records ↓
        </a>
      </Card>
    </>
  );
}
export function Settings({ user, toggle }: { user: Row; toggle: () => void }) {
  const [msg, M] = useState(""),
    [err, E] = useState(""),
    [rev, R] = useState(0),
    ss = useData("auth/sessions", rev);
  async function act(p: string, m: string, b?: Row) {
    try {
      await api("auth/" + p, m, b);
      M("Changes saved.");
      E("");
      R(rev + 1);
      return true;
    } catch (e: any) {
      E(e.message);
      return false;
    }
  }
  return (
    <>
      <Notice error={err || ss.error} />
      {msg && (
        <div role="status" className="callout">
          {msg}
        </div>
      )}
      <div className="twocol">
        <Card title="Profile">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await act(
                "profile",
                "PATCH",
                Object.fromEntries(new FormData(e.currentTarget)),
              );
            }}
          >
            <label>
              Display name
              <input name="name" defaultValue={user.name} required />
            </label>
            <small>
              {user.email} · {user.role}
            </small>
            <Button>Save profile</Button>
          </form>
        </Card>
        <Card title="Password">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (
                await act(
                  "change-password",
                  "POST",
                  Object.fromEntries(new FormData(e.currentTarget)),
                )
              )
                location.assign("/login");
            }}
          >
            <label>
              Current password
              <input
                name="current"
                type="password"
                autoComplete="current-password"
                required
              />
            </label>
            <label>
              New password
              <input
                name="password"
                type="password"
                autoComplete="new-password"
                minLength={12}
                required
              />
            </label>
            <Button>Change password</Button>
          </form>
        </Card>
      </div>
      <Card title="Appearance">
        <button onClick={toggle} className="button secondary">
          Switch light / dark mode
        </button>
      </Card>
      <Card title="Active sessions">
        {(ss.data || []).map((s: Row) => (
          <div className="between" key={s.id}>
            <span>
              {s.current ? "Current session" : "Other session"} ·{" "}
              {s.created.slice(0, 19)}
            </span>
            <button
              className="link"
              onClick={async () => {
                if (
                  confirm("Revoke this session?") &&
                  (await act("sessions/" + s.id, "DELETE")) &&
                  s.current
                )
                  location.assign("/login");
              }}
            >
              Revoke
            </button>
          </div>
        ))}
      </Card>
    </>
  );
}
export function Admin({ user }: { user: Row }) {
  const [rev, R] = useState(0),
    [err, E] = useState(""),
    a = useData("admin/users", rev),
    l = useData("admin/audit-logs", rev),
    h = useData("admin/system-health", rev);
  async function change(id: number, field: string, value: any) {
    if (!confirm("Apply this change and revoke this user’s sessions?")) return;
    try {
      await api(
        "admin/users/" + id + "/" + field,
        "PATCH",
        field === "role" ? { role: value } : { active: value },
      );
      E("");
      R(rev + 1);
    } catch (e: any) {
      E(e.message);
    }
  }
  return (
    <>
      <Notice error={err || a.error || l.error || h.error} />
      <Stats
        items={[
          ["Registered users", a.data?.length ?? "—"],
          ["Active users", a.data?.filter((r: Row) => r.active).length ?? "—"],
          ["API", h.data?.api || "—"],
          ["Database", h.data?.database || "—"],
        ]}
      />
      <Card title="User management">
        {(a.data || []).map((r: Row) => (
          <div className="between" key={r.id}>
            <div>
              <b>{r.name}</b>
              <br />
              <small>{r.email}</small>
            </div>
            <select
              aria-label={"Role for " + r.name}
              disabled={r.id === user.id}
              value={r.role}
              onChange={(e) => change(r.id, "role", e.target.value)}
            >
              {["viewer", "analyst", "admin"].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            <button
              disabled={r.id === user.id}
              className="button secondary"
              onClick={() => change(r.id, "status", !r.active)}
            >
              {r.active ? "Deactivate" : "Activate"}
            </button>
          </div>
        ))}
      </Card>
      <Card title="Latest audit events">
        <Table
          rows={l.data || []}
          columns={[
            ["created", "Time"],
            ["user_id", "User"],
            ["action", "Action"],
            ["status", "Status"],
          ]}
        />
      </Card>
    </>
  );
}
