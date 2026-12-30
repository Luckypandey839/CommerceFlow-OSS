"""Opt-in browser lifecycle and digital QR scan validation (synthetic data)."""
import base64
import csv
import io
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright, expect
import zxingcpp


def main():
    artifacts = Path(os.environ.get("COMMERCEFLOW_DEMO_ARTIFACTS", "demo-artifacts"))
    artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        key = secrets.token_urlsafe(32)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, COMMERCEFLOW_ADMIN_KEY=key,
                   COMMERCEFLOW_DB=str(Path(directory) / "test.db"),
                   COMMERCEFLOW_PUBLIC_URL=base)
        process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "commerceflow.main:app",
            "--host", "127.0.0.1", "--port", str(port)
        ], env=env)
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Server ended unexpectedly")
                try:
                    with urllib.request.urlopen(base + "/api/v1/health", timeout=1):
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("Server did not start")
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1440, "height": 1000},
                                        device_scale_factor=1, accept_downloads=True)
                page.goto(base)
                expect(page.locator("#verify-form")).to_be_visible()
                page.screenshot(path=str(artifacts / "01-verification.png"), full_page=True)
                page.locator("#admin-tab").click()
                page.locator("#key").fill(key)
                page.locator("#auth-form button[type=submit]").click()
                expect(page.locator("#dashboard")).to_be_visible()
                page.locator("#sku").fill("DEMO-001")
                page.locator("#name").fill("Fictional sample product")
                page.locator("#product-form button[type=submit]").click()
                expect(page.locator("#admin-msg")).to_have_text("Product registered.")
                page.locator("#product").select_option(label="Fictional sample product (DEMO-001)")
                page.locator("#batch").fill("DEMO-B01")
                page.locator("#issue-form button[type=submit]").click()
                expect(page.locator("#admin-msg")).to_have_text("1 code(s) issued.")
                code = page.locator("#issued code").inner_text()
                assert len(code) == 32
                with page.expect_download() as qr_info:
                    page.get_by_role("button", name="Download QR").click()
                svg = Path(qr_info.value.path()).read_bytes()
                with page.expect_download() as csv_info:
                    page.locator("#download-csv").click()
                with Path(csv_info.value.path()).open(newline="") as stream:
                    rows = list(csv.DictReader(stream))
                assert len(rows) == 1 and rows[0]["code"] == code
                label = browser.new_page(viewport={"width": 420, "height": 420})
                encoded = base64.b64encode(svg).decode()
                label.set_content(f'<img src="data:image/svg+xml;base64,{encoded}" width="360" height="360" alt="Synthetic QR label">')
                label.locator("img").evaluate("(img) => img.decode()")
                raw = label.locator("img").screenshot()
                decoded = zxingcpp.read_barcode(Image.open(io.BytesIO(raw)))
                assert decoded is not None, "Rendered QR did not decode"
                assert decoded.text == base + "/#code=" + code
                label.close()
                page.screenshot(path=str(artifacts / "02-admin-workspace.png"), full_page=True)
                visitor = browser.new_page(viewport={"width": 390, "height": 844},
                                           is_mobile=True, device_scale_factor=1,
                                           has_touch=True)
                visitor.goto(decoded.text)
                expect(visitor.locator("#code")).to_have_value(code)
                assert "#code=" not in visitor.url
                visitor.locator("#verify-form button").click()
                expect(visitor.locator("#verify-result")).to_contain_text("first check")
                visitor.screenshot(path=str(artifacts / "03-first-check-mobile.png"), full_page=True)
                visitor.locator("#verify-form button").click()
                expect(visitor.locator("#verify-result")).to_contain_text("previously checked")
                visitor.screenshot(path=str(artifacts / "04-repeat-check-mobile.png"), full_page=True)
                page.once("dialog", lambda dialog: dialog.accept())
                page.locator("#registry").get_by_role("button", name="Revoke").click()
                expect(page.locator("#admin-msg")).to_have_text("Code revoked.")
                visitor.locator("#verify-form button").click()
                expect(visitor.locator("#verify-result")).to_contain_text("Revoked code")
                visitor.screenshot(path=str(artifacts / "05-revoked-mobile.png"), full_page=True)
                browser.close()
            print("Browser workflow, CSV export, digital QR decode and code lifecycle passed.")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
