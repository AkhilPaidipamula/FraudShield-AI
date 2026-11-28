"use client";
import Link from "next/link";
import dynamic from "next/dynamic";
import { useState } from "react";
import {
  ShieldCheck,
  ArrowUpRight,
  ArrowRight,
  ScanLine,
  Layers3,
  FlaskConical,
  Eye,
  EyeOff,
} from "lucide-react";
import { api } from "../lib/api";
import { Button } from "./ui/button";
const Scene = dynamic(() => import("./ShieldScene"), { ssr: false });
export const Brand = () => (
  <Link href="/" className="brand">
    <span className="mark">
      <ShieldCheck size={22} />
    </span>
    FraudShield <em>AI</em>
  </Link>
);
export function Landing() {
  return (
    <div className="public">
      <header>
        <Brand />
        <nav>
          <Link href="/about">Methodology</Link>
          <Link href="/login">Sign in</Link>
          <Button asChild>
            <Link href="/register">
              Get started <ArrowUpRight size={16} />
            </Link>
          </Button>
        </nav>
      </header>
      <main className="landing">
        <section className="hero">
          <div>
            <span className="eyebrow">
              <i /> TRANSACTION INTELLIGENCE
            </span>
            <h1>
              Detect Fraud.
              <br />
              <em>Understand Risk.</em>
              <br />
              Make Smarter Decisions.
            </h1>
            <p>
              Review credit card transactions, inspect the signals behind each
              flag, and test the model against real held-out outcomes.
            </p>
            <div className="actions">
              <Button asChild>
                <Link href="/register">
                  Get started <ArrowRight size={16} />
                </Link>
              </Button>
              <Button asChild variant="secondary">
                <a href="#capabilities">Explore platform</a>
              </Button>
            </div>
          </div>
          <div className="sceneWrap">
            <Scene />
            <div className="scenechip chipA">
              <ScanLine size={14} /> Transaction scan
            </div>
            <div className="scenechip chipB">
              <Layers3 size={14} /> Feature evidence
            </div>
            <span className="sceneLabel">FRAUDSHIELD / MODEL INTELLIGENCE</span>
          </div>
        </section>
        <div className="featuregrid" id="capabilities">
          {[
            [
              ScanLine,
              "Transaction review",
              "Score one transaction or upload a CSV for batch analysis.",
            ],
            [
              Layers3,
              "Explainable predictions",
              "Inspect signed SHAP contributions for each numerical feature.",
            ],
            [
              FlaskConical,
              "Held-out testing",
              "Compare predictions with recorded outcomes after inference.",
            ],
          ].map(([Icon, title, desc]: any) => (
            <article key={title}>
              <Icon />
              <h3>{title}</h3>
              <p>{desc}</p>
            </article>
          ))}
        </div>
        <footer>
          <Brand />
          <Link href="/about">Model methodology & architecture ↗</Link>
        </footer>
      </main>
    </div>
  );
}
export function Auth({ register }: { register: boolean }) {
  const [show, S] = useState(false),
    [pw, P] = useState(""),
    [err, E] = useState(""),
    [busy, B] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.currentTarget));
    E("");
    if (register && pw !== d.confirm) {
      E("Passwords must match.");
      return;
    }
    B(true);
    try {
      if (register)
        await api("auth/register", "POST", {
          name: d.name,
          email: d.email,
          password: pw,
        });
      await api("auth/login", "POST", { email: d.email, password: pw });
      location.assign("/dashboard");
    } catch (x: any) {
      E(x.message);
    } finally {
      B(false);
    }
  }
  return (
    <div className="authpage">
      <div className="authart">
        <Brand />
        <Scene />
        <h2>Detect. Explain. Protect.</h2>
        <p>Your local transaction review workspace.</p>
      </div>
      <div className="authform">
        <span className="eyebrow">ANALYST WORKSPACE</span>
        <h1>{register ? "Create your account" : "Welcome back"}</h1>
        <p>
          {register
            ? "Set up a local analyst profile."
            : "Sign in to continue your investigation."}
        </p>
        <form onSubmit={submit}>
          {register && (
            <label>
              Full name
              <input name="name" autoComplete="name" required maxLength={100} />
            </label>
          )}
          <label>
            Email address
            <input name="email" type="email" autoComplete="email" required />
          </label>
          <label>
            Password
            <span className="fieldicon">
              <input
                name="password"
                type={show ? "text" : "password"}
                value={pw}
                onChange={(e) => P(e.target.value)}
                minLength={register ? 12 : 1}
                maxLength={128}
                required
                autoComplete={register ? "new-password" : "current-password"}
              />
              <button
                type="button"
                aria-label="Show or hide password"
                onClick={() => S(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </span>
          </label>
          {register && (
            <>
              <small>
                {pw.length >= 12 && /[a-z]/i.test(pw) && /\d/.test(pw)
                  ? "Password meets requirements"
                  : "Use at least 12 characters, one letter and one number."}
              </small>
              <label>
                Confirm password
                <input
                  name="confirm"
                  type={show ? "text" : "password"}
                  required
                  autoComplete="new-password"
                />
              </label>
            </>
          )}
          {err && (
            <p role="alert" className="error">
              {err}
            </p>
          )}
          <Button disabled={busy}>
            {busy ? "Please wait…" : register ? "Create account" : "Sign in"}{" "}
            <ArrowRight size={16} />
          </Button>
        </form>
        <p>
          <Link href={register ? "/login" : "/register"}>
            {register
              ? "Already registered? Sign in"
              : "New here? Create an account"}{" "}
            ↗
          </Link>
        </p>
      </div>
    </div>
  );
}
export function About() {
  return (
    <main className="about">
      <Brand />
      <h1>About FraudShield AI</h1>
      <p>
        FraudShield scores credit card transactions using the anonymized Kaggle
        / ULB dataset. Each row contains elapsed time, amount and 28 PCA
        features. A score indicates a reason to review a transaction.
      </p>
      <h2>From input to review</h2>
      <p>
        The Next.js interface sends numeric inputs to FastAPI. A saved
        scikit-learn pipeline applies training-window scaling, the selected
        classifier and sigmoid calibration. SQLite stores user-scoped results
        and audit events. SHAP explains the classifier output before
        calibration.
      </p>
      <h2>How the model was tested</h2>
      <p>
        Exact duplicates were removed before splitting by elapsed time. Seven
        model families were evaluated. Average precision ranked the supervised
        candidates. A later validation block set the review threshold using a
        ten-to-one missed-fraud cost. The last 15% of transactions provided the
        final test.
      </p>
      <h2>Scope and limits</h2>
      <p>
        The labels distinguish legitimate and fraudulent transactions. PCA
        component meanings are unavailable. Two historical days provide limited
        evidence for future activity. Drift compares input distributions. New
        confirmed outcomes are needed to measure live accuracy.
      </p>
      <h2>Local access</h2>
      <p>
        Analysts can score and review transactions. Viewers have read access.
        Administrators manage roles and account status. Passwords use Argon2id
        hashing and sessions use rotating refresh tokens.
      </p>
      <h2>Future work</h2>
      <p>
        Validate on additional time windows with compatible features and measure
        the actual cost of false reviews before operational use.
      </p>
      <Button asChild>
        <Link href="/dashboard">
          Open workspace <ArrowRight size={16} />
        </Link>
      </Button>
    </main>
  );
}
