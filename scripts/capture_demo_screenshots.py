#!/usr/bin/env python3
"""Capture 1440x900 Playwright Chrome screenshots of AnomaPay Privacy Lab and verify 0 errors."""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main() -> int:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on(
                "console",
                lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None,
            )

            # 1. Interactive Payment Simulator + 3-Step Demo
            page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                "() => document.getElementById('webcrypto-badge')?.textContent?.includes('WEBCRYPTO SHA-256 VERIFIED')",
                timeout=10000,
            )
            page.locator("#btn-walkthrough").click()
            page.wait_for_function(
                "() => document.getElementById('sim-feedback')?.textContent?.includes('3-Step Demo complete')",
                timeout=10000,
            )
            page.wait_for_timeout(200)
            shot1 = DEMO_DIR / "simulator_top.png"
            page.screenshot(path=str(shot1), full_page=False)
            print(f"[ok] Saved {shot1} ({shot1.stat().st_size} bytes)")

            # 2. Three-Perspective Privacy Visibility Explorer
            page.locator("button[data-tab='visibility']").click()
            page.locator("#btn-explore-update").click()
            page.wait_for_function(
                "() => document.getElementById('webcrypto-receipt-status')?.textContent?.includes('WEBCRYPTO SHA-256 VERIFIED')",
                timeout=10000,
            )
            page.wait_for_timeout(200)
            shot2 = DEMO_DIR / "visibility_explorer.png"
            page.screenshot(path=str(shot2), full_page=False)
            print(f"[ok] Saved {shot2} ({shot2.stat().st_size} bytes)")

            # 3. Guided Onboarding & Interactive Quiz
            page.locator("button[data-tab='onboarding']").click()
            page.locator(".quiz-option[data-q='0'][data-o='1']").click()
            page.wait_for_function(
                "() => document.getElementById('quiz-score')?.textContent?.includes('1/5 correct')",
                timeout=10000,
            )
            page.wait_for_timeout(200)
            shot3 = DEMO_DIR / "onboarding_quiz.png"
            page.screenshot(path=str(shot3), full_page=False)
            print(f"[ok] Saved {shot3} ({shot3.stat().st_size} bytes)")

            # 4. Official Sources & Proof Ledger
            page.goto(f"{base_url}/proof.html", wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                "() => document.getElementById('proof-webcrypto-badge')?.textContent?.includes('WEBCRYPTO SHA-256 VERIFIED')",
                timeout=10000,
            )
            page.wait_for_timeout(200)
            shot4 = DEMO_DIR / "proof_ledger.png"
            page.screenshot(path=str(shot4), full_page=False)
            print(f"[ok] Saved {shot4} ({shot4.stat().st_size} bytes)")

            browser.close()
        httpd.shutdown()
        if errors:
            raise RuntimeError(f"Browser errors encountered: {errors}")
        print("[ok] Browser check passed: console_errors=0, page_errors=0, WEBCRYPTO SHA-256 VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
