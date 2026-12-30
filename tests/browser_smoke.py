"""Optional browser smoke test; requires Playwright and Chromium."""
import os
import tempfile
import threading
from pathlib import Path
from commerceflow.server import create_server
from playwright.sync_api import sync_playwright, expect

def main():
    with tempfile.TemporaryDirectory() as temp:
        token = "browser-test-only-" + "x" * 32
        server = create_server("127.0.0.1", 0, Path(temp) / "test.sqlite", token)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                executable = os.getenv("CHROMIUM_PATH")
                kwargs = {"executable_path": executable} if executable else {}
                browser = p.chromium.launch(**kwargs)
                page = browser.new_page(viewport={"width": 1280, "height": 800}, accept_downloads=True)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}")
                page.get_by_role("button", name="Merchant console").click()
                page.get_by_label("Admin token").fill(token)
                page.get_by_role("button", name="Unlock console").click()
                page.get_by_label("Product name").fill("Browser sample")
                page.get_by_label("Batch reference").fill("SMOKE-001")
                page.get_by_label("Number of codes").fill("2")
                page.get_by_role("button", name="Generate codes").click()
                expect(page.locator("#issued")).to_have_text("2")
                code = page.locator("#generated-codes").inner_text().splitlines()[0]
                with page.expect_download() as download_info:
                    page.get_by_role("button", name="Download codes CSV").click()
                csv = Path(temp) / "download.csv"
                download_info.value.save_as(csv)
                assert code in csv.read_text()
                page.get_by_role("button", name="Verify product", exact=True).first.click()
                page.get_by_label("Verification code").fill(code)
                page.locator("#verify-form button").click()
                expect(page.locator("#verify-result")).to_contain_text("First recorded check")
                page.locator("#verify-form button").click()
                expect(page.locator("#verify-result")).to_contain_text("Previously checked")
                page.get_by_role("button", name="Merchant console").click()
                page.get_by_role("button", name="Refresh").click()
                expect(page.locator("#checked")).to_have_text("1")
                expect(page.locator("#checks")).to_have_text("2")
                page.get_by_role("button", name="Lock console").click()
                expect(page.locator("#login-card")).to_be_visible()
                page.set_viewport_size({"width": 375, "height": 812})
                page.get_by_role("button", name="Verify product", exact=True).first.click()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not errors, errors
                browser.close()
                print("Browser smoke passed: login, issue, CSV, first/repeat, summary, lock, mobile width.")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

if __name__ == "__main__":
    main()
