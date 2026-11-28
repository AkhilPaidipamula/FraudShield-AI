"use client";
import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  LayoutDashboard,
  ScanLine,
  Files,
  FlaskConical,
  Layers3,
  ChartNoAxesCombined,
  History as HistoryIcon,
  Activity,
  FileText,
  ShieldCheck,
  Settings as Gear,
  PanelLeftClose,
  Menu,
  Search,
  SunMoon,
  Bell,
  LogOut,
  ArrowUpRight,
} from "lucide-react";
import { api, Row } from "../lib/api";
import { Brand, Landing, Auth, About } from "./Public";
import { Wait, Notice } from "./Shared";
const workflows = () => import("./Workflows"),
  dash = () => import("./Dashboards");
const Single = dynamic(() => workflows().then((m) => m.Single)),
  Batch = dynamic(() => workflows().then((m) => m.Batch)),
  History = dynamic(() => workflows().then((m) => m.History));
const Overview = dynamic(() => dash().then((m) => m.Overview)),
  Explain = dynamic(() => dash().then((m) => m.Explain)),
  Performance = dynamic(() => dash().then((m) => m.Performance)),
  Monitoring = dynamic(() => dash().then((m) => m.Monitoring)),
  Reports = dynamic(() => dash().then((m) => m.Reports)),
  Admin = dynamic(() => dash().then((m) => m.Admin)),
  Settings = dynamic(() => dash().then((m) => m.Settings));
const links = [
  ["dashboard", "Overview", LayoutDashboard, "Workspace"],
  ["single-detection", "Single detection", ScanLine, "Workspace"],
  ["batch-detection", "Batch detection", Files, "Workspace"],
  ["testing-lab", "Testing laboratory", FlaskConical, "Workspace"],
  ["explainability", "Explainable AI", Layers3, "Intelligence"],
  [
    "model-performance",
    "Model performance",
    ChartNoAxesCombined,
    "Intelligence",
  ],
  ["history", "Transaction history", HistoryIcon, "Intelligence"],
  ["monitoring", "Model monitoring", Activity, "Intelligence"],
  ["reports", "Reports", FileText, "Intelligence"],
  ["admin", "Administration", ShieldCheck, "Account"],
  ["settings", "Settings", Gear, "Account"],
] as const;
export default function Platform({ page }: { page: string }) {
  const [user, U] = useState<Row | null>(null),
    [err, E] = useState(""),
    [fold, F] = useState(false),
    [mobile, M] = useState(false),
    [alert, A] = useState(""),
    [q, Q] = useState("");
  const publicPage = ["", "login", "register", "about"].includes(page);
  useEffect(() => {
    document.documentElement.dataset.theme =
      localStorage.getItem("fs-theme") || "dark";
    if (!publicPage)
      api("auth/me")
        .then(U)
        .catch(() => location.replace("/login"));
  }, [publicPage]);
  const toggle = () => {
    const t =
      document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = t;
    localStorage.setItem("fs-theme", t);
  };
  if (page === "") return <Landing />;
  if (page === "login" || page === "register")
    return <Auth register={page === "register"} />;
  if (page === "about") return <About />;
  if (!user)
    return (
      <main className="about">
        <Wait error={err} />
      </main>
    );
  const items = links.filter(
    ([p]) =>
      !(p === "admin" && user.role !== "admin") &&
      !(
        user.role === "viewer" &&
        ["single-detection", "batch-detection", "testing-lab"].includes(p)
      ),
  );
  const item = items.find(([p]) => p === page);
  return (
    <div
      className={
        "shell " + (fold ? "fold " : "") + (mobile ? "mobileOpen" : "")
      }
    >
      <aside>
        <Brand />
        <div className="sideNav">
          {["Workspace", "Intelligence", "Account"].map((group) => (
            <div key={group}>
              <span className="navlabel">{group}</span>
              {items
                .filter((x) => x[3] === group)
                .map(([p, t, Icon]) => (
                  <Link
                    key={p}
                    className={p === page ? "selected" : ""}
                    title={t}
                    href={"/" + p}
                    onClick={() => M(false)}
                  >
                    <Icon size={18} />
                    <span>{t}</span>
                  </Link>
                ))}
            </div>
          ))}
        </div>
        <div className="sidefoot">
          <i /> Local workspace{" "}
          <Link href="/about" aria-label="About the project">
            <ArrowUpRight size={14} />
          </Link>
        </div>
      </aside>
      <div className="mainpane">
        <header className="top">
          <button
            aria-label="Toggle navigation"
            onClick={() => {
              if (innerWidth < 820) M(!mobile);
              else F(!fold);
            }}
          >
            <Menu size={19} />
          </button>
          <span className="crumb">
            Workspace <b>/</b> {item?.[1] || "Page"}
          </span>
          <form className="navsearch" action="/history">
            <Search size={15} />
            <input
              name="q"
              aria-label="Search transactions"
              placeholder="Search transactions"
              value={q}
              onChange={(e) => Q(e.target.value)}
            />
          </form>
          <button
            title="Switch theme"
            aria-label="Switch theme"
            onClick={toggle}
          >
            <SunMoon size={18} />
          </button>
          <button
            title="Monitoring notices"
            aria-label="Monitoring notices"
            onClick={async () => {
              if (alert) {
                A("");
                return;
              }
              try {
                const m = await api("models/drift");
                A(
                  "Monitoring: " +
                    m.status +
                    " · " +
                    m.rows +
                    " recent transactions.",
                );
              } catch (e: any) {
                E(e.message);
              }
            }}
          >
            <Bell size={18} />
          </button>
          <Link href="/settings" title={user.name} className="avatar">
            {user.name.slice(0, 1).toUpperCase()}
          </Link>
          <button
            aria-label="Log out"
            onClick={async () => {
              try {
                await api("auth/logout", "POST");
                location.assign("/login");
              } catch (e: any) {
                E(e.message);
              }
            }}
          >
            <LogOut size={17} />
          </button>
        </header>
        <main className="workspace">
          <Notice error={err} />
          {alert && (
            <div role="status" className="callout">
              {alert} <Link href="/monitoring">View monitoring →</Link>
            </div>
          )}
          <div className="pagetitle">
            <div>
              <span className="eyebrow">{item?.[3] || "WORKSPACE"}</span>
              <h1>{item?.[1] || "Page unavailable"}</h1>
            </div>
            <span className="role">
              <i />
              {user.role}
            </span>
          </div>
          {!item ? (
            <p>
              This page is unavailable for your account.{" "}
              <Link href="/dashboard">Return to overview</Link>
            </p>
          ) : page === "dashboard" ? (
            <Overview user={user} />
          ) : page === "single-detection" ? (
            <Single />
          ) : page === "batch-detection" ? (
            <Batch key="batch" />
          ) : page === "testing-lab" ? (
            <Batch key="lab" lab />
          ) : page === "history" ? (
            <History />
          ) : page === "explainability" ? (
            <Explain />
          ) : page === "model-performance" ? (
            <Performance />
          ) : page === "monitoring" ? (
            <Monitoring />
          ) : page === "reports" ? (
            <Reports />
          ) : page === "admin" ? (
            <Admin user={user} />
          ) : (
            <Settings user={user} toggle={toggle} />
          )}
        </main>
      </div>
    </div>
  );
}
