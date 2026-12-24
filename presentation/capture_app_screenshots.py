"""Capture live Light & Dark Mode screenshots of the MFI web app via Playwright.

Starts uvicorn on 127.0.0.1:8766 with proxy variables cleared, verifies
zero console/page errors, tests Dark Mode via the Settings Drawer, checks
375px mobile overflow, and saves 5 retina PNGs to presentation/screenshots/.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "presentation" / "screenshots"
PORT = 8766
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_server(timeout_s: float = 15.0) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with opener.open(f"{BASE_URL}/", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("Uvicorn server did not become ready in time.")


def launch_browser(pw):
    for channel in ("msedge", "chrome", None):
        try:
            if channel:
                return pw.chromium.launch(channel=channel, headless=True)
            return pw.chromium.launch(headless=True)
        except Exception:
            continue
    raise RuntimeError("Could not launch Edge, Chrome, or Chromium via Playwright.")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        env.pop(k, None)
    env["NO_PROXY"] = "127.0.0.1,localhost"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "prototype.backend.app:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        wait_for_server()
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            page = context.new_page()
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            # 1. View 1: Field Edge (Light Mode, Offline Queue active with 1 queued event)
            page.goto(BASE_URL, wait_until="networkidle")
            page.evaluate("localStorage.setItem('mfi_theme', 'light')")
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(300)
            if page.get_attribute("#network-toggle-btn", "data-mode") != "offline":
                page.click("#network-toggle-btn")
                page.wait_for_timeout(200)
            if page.locator("#generate-sample-photo-btn").count() > 0:
                page.click("#generate-sample-photo-btn")
                page.wait_for_timeout(350)
            page.click("#kyc-form button[type='submit']")
            page.wait_for_timeout(400)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.screenshot(path=str(OUT_DIR / "app_01_field_edge_light.png"))
            if page.get_attribute("#network-toggle-btn", "data-mode") == "offline":
                page.click("#network-toggle-btn")
                page.wait_for_timeout(200)

            # 2. View 2: Underwriting & Maker-Checker SoD 403 alert (Light Mode)
            page.click("#tab-underwriting")
            page.wait_for_timeout(400)
            # Trigger same-user Maker==Checker approval attempt if an Approve button exists
            approve_btns = page.locator("#view-underwriting button:has-text('Approve')")
            if approve_btns.count() > 0:
                approve_btns.first.click()
                page.wait_for_timeout(500)
            page.screenshot(path=str(OUT_DIR / "app_02_underwriting_sod_light.png"))

            # 3. Switch to Dark Mode via Settings Drawer UI -> View 3: Repayment & Auto-Recon
            page.click("#settings-open-btn")
            page.wait_for_timeout(250)
            page.click('[data-theme-choice="dark"]')
            page.wait_for_timeout(250)
            theme_val = page.evaluate("document.documentElement.dataset.theme")
            assert theme_val == "dark", f"Expected data-theme='dark', got {theme_val!r}"
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)

            page.click("#tab-repayment")
            page.wait_for_timeout(400)
            page.screenshot(path=str(OUT_DIR / "app_03_repayment_recon_dark.png"))

            # 4. View 4: Central Bank Audit + Verify Hash Chain (Dark Mode, as Central Bank Auditor)
            page.select_option("#role-select", "Central Bank Auditor")
            page.wait_for_timeout(200)
            page.click("#tab-audit")
            page.wait_for_timeout(500)
            verify_btn = page.locator("#view-audit button:has-text('Verify')")
            if verify_btn.count() > 0:
                verify_btn.first.click()
                page.wait_for_timeout(500)
            page.screenshot(path=str(OUT_DIR / "app_04_audit_chain_dark.png"))

            # 5. Settings Drawer Open in Dark Mode
            page.click("#settings-open-btn")
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT_DIR / "app_05_settings_dark_mode.png"))

            # 6. Mobile 375x812 overflow check
            page.keyboard.press("Escape")
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(300)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 2, f"Mobile 375px horizontal overflow detected: {overflow}px"

            browser.close()

        # Filter out expected 403 console resource errors triggered during SoD demo
        unexpected = [e for e in console_errors if "403" not in e]
        assert not unexpected, f"Unexpected console errors: {unexpected}"
        assert not page_errors, f"Page errors: {page_errors}"

        for fn in sorted(OUT_DIR.glob("*.png")):
            print(f"Captured: {fn.name} ({fn.stat().st_size} bytes)")
        print("Playwright UI & Dark Mode verification PASSED.")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
