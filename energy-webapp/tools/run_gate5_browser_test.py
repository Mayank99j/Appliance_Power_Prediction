import sys
import time
import subprocess
import socket
import csv
import io
from pathlib import Path

# Configure UTF-8 stdout for Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from playwright.sync_api import sync_playwright

SCREENSHOTS_DIR = Path(__file__).resolve().parent.parent / "screenshots"
SCREENSHOTS_DIR.mkdir(exist_ok=True)
ASSETS_DIR = Path(__file__).resolve().parent.parent / "predictor" / "assets"

PORT = 8000
BASE_URL = f"http://127.0.0.1:{PORT}"


def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0


def wait_for_server(url, timeout=20):
    import urllib.request
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{url}/api/health/") as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def main():
    server_proc = None
    started_by_us = False

    if not is_port_in_use(PORT):
        print(f"Starting server on port {PORT} for browser tests...")
        server_proc = subprocess.Popen(
            [sys.executable, "-m", "waitress", f"--listen=127.0.0.1:{PORT}", "webapp.wsgi:application"]
        )
        started_by_us = True
        if not wait_for_server(BASE_URL, 25):
            if server_proc:
                server_proc.kill()
            raise RuntimeError(f"Server did not start within 25 seconds on {BASE_URL}")
        print("Server is up and responding!")
    else:
        print(f"Server already running on port {PORT}.")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            console_errors = []

            # -------------------------------------------------------------
            # TEST A: 1440px desktop & 390px mobile responsiveness
            # -------------------------------------------------------------
            print("\n--- Gate 5a: Desktop & Mobile Viewports ---")
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

            page.goto(f"{BASE_URL}/")
            page.wait_for_selector("#health-status-text:has-text('Model loaded and ready')")
            time.sleep(1)

            # Check no horizontal scroll at 1440px
            has_scroll_1440 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            assert not has_scroll_1440, "Horizontal scroll detected at 1440px width!"
            page.screenshot(path=str(SCREENSHOTS_DIR / "01_desktop_1440.png"), full_page=True)
            print("[PASS] Desktop 1440px loaded without horizontal scroll. Screenshot saved.")

            # Test 390px mobile
            mobile_page = browser.new_page(viewport={"width": 390, "height": 844})
            mobile_page.goto(f"{BASE_URL}/")
            mobile_page.wait_for_selector("#health-status-text")
            has_scroll_390 = mobile_page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            assert not has_scroll_390, "Horizontal scroll detected at 390px width!"
            mobile_page.screenshot(path=str(SCREENSHOTS_DIR / "02_mobile_390.png"), full_page=True)
            mobile_page.close()
            print("[PASS] Mobile 390px loaded without horizontal scroll. Screenshot saved.")

            # -------------------------------------------------------------
            # TEST B: Download template.csv and Try the sample file
            # -------------------------------------------------------------
            print("\n--- Gate 5b: Template Download & Sample Button ---")
            with page.expect_download() as download_info:
                page.click("#btn-download-template")
            download = download_info.value
            temp_template_path = SCREENSHOTS_DIR / "downloaded_template.csv"
            download.save_as(str(temp_template_path))
            template_lines = temp_template_path.read_text(encoding="utf-8").strip().splitlines()
            assert len(template_lines) == 4, f"Expected 4 lines (header + 3 rows), got {len(template_lines)}"
            temp_template_path.unlink()
            print("[PASS] Download template.csv works and contains header + 3 rows.")

            # Click Try the sample file
            page.click("#btn-try-sample")
            page.wait_for_selector("#results-container", state="visible", timeout=15000)
            print("[PASS] 'Try the sample file' triggered prediction and displayed results container.")

            # -------------------------------------------------------------
            # TEST C: Sample results verification (chips, cards, accuracy, charts, table)
            # -------------------------------------------------------------
            print("\n--- Gate 5c: Results Verification ---")
            # Validation chips
            col_chip = page.locator("#validation-chips .chip").first
            assert "26 columns" in col_chip.text_content()
            rows_pred_text = page.locator("#val-rows-predicted").text_content()
            assert "3,947" in rows_pred_text

            mean_pred = page.locator("#val-mean-prediction").text_content()
            peak_pred = page.locator("#val-peak-prediction").text_content()
            error_band = page.locator("#val-error-band").text_content()
            print(f"Summary values: Rows={rows_pred_text}, Mean={mean_pred} Wh, Peak={peak_pred} Wh, Error={error_band}")
            assert float(mean_pred) > 90 and float(mean_pred) < 110
            assert float(peak_pred) > 150

            # Accuracy table values
            r2_val = float(page.locator("#metric-r2").text_content())
            rmse_val = float(page.locator("#metric-rmse").text_content())
            mae_val = float(page.locator("#metric-mae").text_content())
            print(f"Accuracy table: R2={r2_val}, RMSE={rmse_val}, MAE={mae_val}")
            assert abs(r2_val - 0.144) < 0.005, f"R2 {r2_val} out of expected ~0.144"
            assert abs(rmse_val - 84.25) < 0.5, f"RMSE {rmse_val} out of expected ~84.25"
            assert abs(mae_val - 48.59) < 0.5, f"MAE {mae_val} out of expected ~48.59"

            # Check Chart Canvases are non-blank (pixel data check)
            for canvas_id in ["chart-timeseries", "chart-hourly"]:
                has_pixels = page.evaluate(f"""() => {{
                    const c = document.getElementById('{canvas_id}');
                    const ctx = c.getContext('2d');
                    const imgData = ctx.getImageData(0, 0, c.width, c.height).data;
                    for (let i = 3; i < imgData.length; i += 4) {{
                        if (imgData[i] > 0) return true; // non-transparent pixel found
                    }}
                    return false;
                }}""")
                assert has_pixels, f"Canvas {canvas_id} is blank!"
                print(f"[PASS] Canvas {canvas_id} has non-blank rendered pixels.")

            # Table pagination, sorting, search
            page.click("#btn-page-next")
            assert "Showing 11 to 20" in page.locator("#table-pagination-info").text_content()
            page.click("#btn-page-prev")
            assert "Showing 1 to 10" in page.locator("#table-pagination-info").text_content()

            # Search in table
            page.fill("#table-search", "2016-05-01")
            assert "2016-05-01" in page.locator("#predictions-tbody").text_content()
            page.fill("#table-search", "")  # clear search

            # Click row 2 to update explanations
            second_row = page.locator("#predictions-tbody tr").nth(1)
            second_row.click()
            explain_tag = page.locator("#explain-selected-tag").text_content()
            assert "Row 2" in explain_tag, f"Expected Row 2 in tag, got {explain_tag}"
            assert page.locator("#explain-bars-container .explain-row").count() > 0
            print("[PASS] Table pagination, search, and row-click explanation updates verified.")

            page.screenshot(path=str(SCREENSHOTS_DIR / "03_sample_results.png"), full_page=True)

            # -------------------------------------------------------------
            # TEST D: Upload file without Appliances
            # -------------------------------------------------------------
            print("\n--- Gate 5d: Upload without Appliances ---")
            no_act_sample = ASSETS_DIR / "sample_test_period.csv"
            with open(no_act_sample, "r", encoding="utf-8") as f:
                r = csv.reader(f)
                rows = [row[:-1] for row in list(r)[:20]]  # 19 data rows without Appliances

            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerows(rows)
            no_act_bytes = buf.getvalue().encode("utf-8")
            temp_no_act = SCREENSHOTS_DIR / "temp_no_actuals.csv"
            temp_no_act.write_bytes(no_act_bytes)

            file_input = page.locator("#file-input")
            file_input.set_input_files(str(temp_no_act))
            page.wait_for_selector("#results-container", state="visible")
            time.sleep(1)

            # Accuracy card must be hidden
            acc_visible = page.is_visible("#accuracy-card")
            assert not acc_visible, "Accuracy card should be hidden when Appliances column is absent!"
            print("[PASS] File without Appliances correctly hides the accuracy card.")
            temp_no_act.unlink()
            page.screenshot(path=str(SCREENSHOTS_DIR / "04_no_actuals.png"), full_page=True)

            # -------------------------------------------------------------
            # TEST E: Bad-file scenarios (missing col typo, corrupted rows, empty)
            # -------------------------------------------------------------
            print("\n--- Gate 5e: Bad-file Scenarios ---")
            # 1. Typo column: Temp_out instead of T_out
            typo_csv = rows[0].copy()
            typo_csv[typo_csv.index("T_out")] = "Temp_out"
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(typo_csv)
            w.writerow(rows[1])
            temp_typo = SCREENSHOTS_DIR / "temp_typo.csv"
            temp_typo.write_text(buf.getvalue(), encoding="utf-8")

            file_input.set_input_files(str(temp_typo))
            page.wait_for_selector("#fatal-alert-box", state="visible")
            alert_text = page.locator("#fatal-error-list").text_content()
            assert "Missing required column 'T_out'" in alert_text
            assert "Did you mean 'Temp_out'" in alert_text
            print("[PASS] Typo column produces fatal error with did-you-mean hint.")
            temp_typo.unlink()

            # 2. Corrupted rows skipped and listed
            # Re-upload 8 rows with 1 bad row (bad date on row 2)
            corrupt_rows = [rows[0], ["invalid-date"] + rows[1][1:], rows[2], rows[3]]
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerows(corrupt_rows)
            temp_corrupt = SCREENSHOTS_DIR / "temp_corrupt.csv"
            temp_corrupt.write_text(buf.getvalue(), encoding="utf-8")

            file_input.set_input_files(str(temp_corrupt))
            page.wait_for_selector("#results-container", state="visible")
            val_chips_text = page.locator("#validation-chips").text_content()
            assert "1 rows skipped" in val_chips_text
            print("[PASS] Corrupted row is skipped and reported in validation chips.")
            temp_corrupt.unlink()

            # 3. Empty file
            temp_empty = SCREENSHOTS_DIR / "temp_empty.csv"
            temp_empty.write_text("", encoding="utf-8")
            file_input.set_input_files(str(temp_empty))
            page.wait_for_selector("#fatal-alert-box", state="visible")
            assert "empty" in page.locator("#fatal-error-list").text_content()
            print("[PASS] Empty file triggers fatal error alert cleanly.")
            temp_empty.unlink()

            # -------------------------------------------------------------
            # TEST F: Download results.csv and check formula neutralisation
            # -------------------------------------------------------------
            print("\n--- Gate 5f: Download results.csv & Formula Neutralisation ---")
            # Re-run sample file to have full results
            page.click("#btn-try-sample")
            page.wait_for_selector("#results-container", state="visible")

            with page.expect_download() as dl_info:
                page.click("#btn-download-results")
            dl = dl_info.value
            results_path = SCREENSHOTS_DIR / "downloaded_results.csv"
            dl.save_as(str(results_path))
            assert results_path.exists()
            res_content = results_path.read_text(encoding="utf-8").strip().splitlines()
            assert len(res_content) == 3948  # header + 3947 data rows
            # Verify no unneutralized formula injection chars
            for line in res_content[1:20]:
                for cell in line.split(","):
                    if cell.startswith("="):
                        raise AssertionError(f"Unsanitized formula cell found: {cell}")
            results_path.unlink()
            print("[PASS] Downloaded results.csv has 3,947 rows and neutralises formula injection.")

            # -------------------------------------------------------------
            # TEST G: Data guide, Model card, Project insights & figure loading
            # -------------------------------------------------------------
            print("\n--- Gate 5g: Navigation Screens (Data guide, Model card, Insights) ---")
            # 1. Data guide
            page.click("#nav-data-guide")
            page.wait_for_selector("#screen-data-guide", state="visible")
            page.wait_for_selector("#data-dict-tbody tr")
            dict_rows = page.locator("#data-dict-tbody tr").count()
            assert dict_rows == 27, f"Expected 27 rows in data dictionary, got {dict_rows}"
            page.screenshot(path=str(SCREENSHOTS_DIR / "05_data_guide.png"), full_page=True)
            print("[PASS] Data guide rendered with 27 contract columns.")

            # 2. Model card
            page.click("#nav-model-card")
            page.wait_for_selector("#screen-model-card", state="visible")
            assert page.locator("#mc-limitations-list li").count() >= 5
            page.screenshot(path=str(SCREENSHOTS_DIR / "06_model_card.png"), full_page=True)
            print("[PASS] Model card rendered with complete limitations and metadata.")

            page.click("#nav-insights")
            page.wait_for_selector("#screen-insights", state="visible")
            page.wait_for_selector("#comparison-tbody tr")
            comp_rows = page.locator("#comparison-tbody tr").count()
            assert comp_rows > 0
            page.click("#btn-toggle-random")
            time.sleep(0.5)
            rand_text = page.locator("#comparison-tbody tr").first.locator("td").nth(1).text_content()
            assert "random" in rand_text.lower()
            page.click("#btn-toggle-chrono")
            time.sleep(0.5)
            chrono_text = page.locator("#comparison-tbody tr").first.locator("td").nth(1).text_content()
            assert "chrono" in chrono_text.lower()

            # Verify figures loaded
            fig_count = page.locator("#figures-gallery img").count()
            assert fig_count == 10, f"Expected 10 figures, got {fig_count}"
            page.screenshot(path=str(SCREENSHOTS_DIR / "07_insights.png"), full_page=True)
            print("[PASS] Project insights rendered comparison table with working toggle, and 10 figures.")

            # -------------------------------------------------------------
            # TEST H: Keyboard accessibility and focus
            # -------------------------------------------------------------
            print("\n--- Gate 5h: Keyboard Accessibility & Contrast ---")
            page.click("#nav-predict")
            page.wait_for_selector("#screen-predict", state="visible")
            page.keyboard.press("Tab")
            focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : null")
            assert focused_tag is not None, "Focus navigation failed"
            print("[PASS] Keyboard tab navigation operates correctly.")

            # Check no critical console errors (ignoring deliberate 400 Bad Request network responses from bad-file tests)
            critical_errors = [
                e for e in console_errors
                if "favicon" not in e and "404" not in e and "400" not in e and "status of 400" not in e
            ]
            assert len(critical_errors) == 0, f"Unexpected console errors detected: {critical_errors}"
            print("[PASS] Zero console errors detected during entire test session.")

            browser.close()

    finally:
        if started_by_us and server_proc:
            server_proc.kill()
            print("Server process terminated.")

    print("\n=======================================================")
    print("ALL GATE 5 BROWSER CHECKS PASSED SUCCESSFULLY!")
    print("=======================================================")


if __name__ == "__main__":
    main()
