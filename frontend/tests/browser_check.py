"""Start the built UI and API on localhost for a real-browser acceptance pass."""

from pathlib import Path
import os, secrets, shutil, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]


def main():
    temp = tempfile.TemporaryDirectory()
    state = Path(temp.name)
    env = os.environ.copy()
    env.update(
        FRAUDSHIELD_STATE=str(state),
        NO_PROXY="localhost,127.0.0.1",
        no_proxy="localhost,127.0.0.1",
        NEXT_TELEMETRY_DISABLED="1",
    )
    env.pop("DATABASE_URL", None)
    procs = []
    handles = []
    shots = ROOT / "screenshots"
    shots.mkdir(exist_ok=True)
    try:
        for cmd, cwd, name in [
            (
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.app.main:app",
                    "--port",
                    "8000",
                ],
                ROOT,
                "api",
            ),
            (
                [
                    "node",
                    "node_modules/next/dist/bin/next",
                    "start",
                    "-H",
                    "127.0.0.1",
                    "-p",
                    "3000",
                ],
                ROOT / "frontend",
                "next",
            ),
        ]:
            f = (state / (name + ".log")).open("w+")
            handles.append(f)
            procs.append(
                subprocess.Popen(
                    cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT
                )
            )
        base = "http://127.0.0.1:3000"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for url in ["http://127.0.0.1:8000/ready", base]:
            for _ in range(120):
                if any(p.poll() is not None for p in procs):
                    raise RuntimeError(
                        "A local port is occupied or server startup failed."
                    )
                try:
                    with opener.open(url, timeout=2) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.3)
            else:
                raise RuntimeError("Local server failed to become ready")
        with sync_playwright() as pw:
            opts = {"headless": True}
            chrome = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
            if chrome:
                opts["executable_path"] = chrome
            browser = pw.chromium.launch(
                **opts,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--enable-unsafe-swiftshader",
                ],
            )
            ctx = browser.new_context(
                viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
            )
            page = ctx.new_page()
            page.set_default_timeout(20000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base)
            expect(page.get_by_role("heading", level=1)).to_contain_text("Detect Fraud")
            page.wait_for_timeout(1000)
            page.screenshot(path=shots / "01_landing.png")
            print("PASS landing", flush=True)
            page.goto(base + "/dashboard")
            page.wait_for_url("**/login")
            print("PASS protected route", flush=True)
            page.goto(base + "/register")
            secret = "T9" + secrets.token_urlsafe(18)
            email = secrets.token_hex(5) + "@example.org"
            page.get_by_label("Full name").fill("Demo Analyst")
            page.get_by_label("Email address").fill(email)
            page.locator("[name=password]").fill(secret)
            page.get_by_label("Confirm password").fill(secret + "a")
            page.get_by_role("button", name="Create account").click()
            expect(page.locator("p.error")).to_contain_text("match")
            page.get_by_label("Confirm password").fill(secret)
            page.get_by_role("button", name="Create account").click()
            page.wait_for_url("**/dashboard")
            print("PASS registration and form validation", flush=True)
            page.goto(base + "/single-detection")
            page.get_by_role("button", name="Fraud sample").click()
            expect(
                page.get_by_text("Transaction HOLD-", exact=False).first
            ).to_be_visible()
            page.get_by_role("button", name="Analyze transaction").click()
            expect(page.get_by_text("Recorded label:", exact=False)).to_be_visible()
            expect(
                page.get_by_text("Why this transaction received its score")
            ).to_be_visible()
            page.screenshot(path=shots / "02_single_detection.png", full_page=True)
            with page.expect_download() as download:
                page.get_by_text("Download PDF", exact=False).first.click()
            assert download.value.suggested_filename.endswith(".pdf")
            print("PASS inference, SHAP, reveal and PDF", flush=True)
            page.goto(base + "/testing-lab")
            page.get_by_label("Testing dataset").select_option("mixed_test")
            page.get_by_role("button", name="Run test").click()
            expect(page.get_by_text("Recorded outcomes", exact=True)).to_be_visible()
            page.screenshot(path=shots / "03_testing_lab.png", full_page=True)
            page.get_by_label("Testing dataset").select_option("invalid_schema_test")
            page.get_by_role("button", name="Run test").click()
            expect(page.locator("p.error")).to_contain_text("Missing")
            print("PASS testing laboratory and input errors", flush=True)
            page.goto(base + "/batch-detection")
            page.locator("input[type=file]").set_input_files(
                str(ROOT / "data/demo/inputs/mixed_test.csv")
            )
            page.get_by_role("button", name="Analyze batch").click()
            expect(page.get_by_text("Batch results", exact=True)).to_be_visible()
            page.get_by_role("button", name="Next", exact=True).click()
            expect(page.get_by_text("Page 2 of", exact=False)).to_be_visible()
            print("PASS batch upload and pagination", flush=True)
            page.goto(base + "/dashboard")
            expect(page.get_by_text("Recent flagged transactions")).to_be_visible()
            page.wait_for_timeout(1800)
            page.screenshot(path=shots / "04_dashboard.png", full_page=True)
            page.get_by_role("button", name="Switch theme").click()
            assert page.locator("html").get_attribute("data-theme") == "light"
            page.get_by_role("button", name="Switch theme").click()
            page.goto(base + "/model-performance")
            expect(page.get_by_text("Official test confusion matrix")).to_be_visible()
            page.goto(base + "/monitoring")
            expect(page.get_by_text("Distribution monitoring")).to_be_visible()
            page.goto(base + "/explainability")
            page.get_by_label("Recent transaction").select_option(index=1)
            page.get_by_text("Individual SHAP waterfall", exact=True).click()
            expect(page.get_by_text("Other 22", exact=True)).to_be_visible()
            page.goto(base + "/history")
            expect(page.get_by_text("Prediction records")).to_be_visible()
            with page.expect_download() as download:
                page.get_by_text("Export CSV", exact=False).click()
            assert download.value.suggested_filename.endswith(".csv")
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(base + "/dashboard")
            expect(page.get_by_text("Risk distribution", exact=True)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.wait_for_timeout(1800)
            page.screenshot(path=shots / "05_mobile.png", full_page=True)
            page.get_by_role("button", name="Toggle navigation").click()
            expect(page.get_by_role("link", name="Testing laboratory")).to_be_visible()
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.get_by_role("button", name="Log out").click()
            page.wait_for_url("**/login")
            page.get_by_label("Email address").fill(email)
            page.locator("[name=password]").fill(secret)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/dashboard")
            print(
                "PASS dashboards, history CSV, theme, responsive navigation, logout and login",
                flush=True,
            )
            assert not errors, errors
            browser.close()
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(timeout=15)
        for f in handles:
            if sys.exc_info()[0]:
                f.seek(0)
                print(f.read()[-3500:])
            f.close()
        temp.cleanup()


if __name__ == "__main__":
    main()
