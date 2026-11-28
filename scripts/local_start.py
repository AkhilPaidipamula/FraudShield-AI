"""Readiness checks used by the Windows launcher."""

import argparse
import socket
import time
import urllib.error
import urllib.request


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    if args.check:
        for port in [3000, 8000]:
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    raise SystemExit(
                        f"Port {port} is in use. Close the previous server or use alternate ports as described in README.md."
                    )
        return
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for url in ["http://127.0.0.1:8000/ready", "http://127.0.0.1:3000"]:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            try:
                with opener.open(url, timeout=3) as res:
                    if res.status == 200:
                        break
            except (TimeoutError, urllib.error.URLError):
                time.sleep(1)
        else:
            raise SystemExit(f"{url} did not become ready. Inspect the server windows.")


if __name__ == "__main__":
    main()
