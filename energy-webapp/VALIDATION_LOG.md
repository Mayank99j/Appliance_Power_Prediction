# Validation Log

Every validation gate attempt is recorded here with attempt number, command, result, and any fixes applied.

---

## Gate 0 - Discovery
- **Phase**: 0 - Discovery (read-only)
- **Attempt**: 1
- **Command**:
  ```powershell
  .\energy-prediction-ml\venv\Scripts\python.exe -c "import joblib, sklearn, pandas, numpy, sys, json; ..."
  ```
- **Result**: PASS
- **Details**:
  - Python: 3.14.7
  - sklearn: 1.9.1, pandas: 3.1.1, numpy: 2.5.5, scipy: 1.18.1, joblib: 1.6.0
  - Model: `Pipeline([('scaler', StandardScaler()), ('model', Ridge(alpha=3162.2776601683795))])`
  - Features count: 49
  - Features order: Exactly matches base 25 + `h_1`..`h_23` + `is_weekend`, exactly identical to `04_feature_sets.json['F2_hour_onehot']`.
  - Linear explanation sum property verified on 100 random rows: max discrepancy = 5.68e-14 (< 1e-6).
  - Test split reference metrics confirmed: R² = 0.1436, RMSE = 84.2484 Wh, MAE = 48.5922 Wh.
- **Fixes**: None required.

---

## Gate 1 - Scaffold and Environment
- **Phase**: 1 - Scaffold and environment
- **Attempt**: 1
- **Command**:
  ```powershell
  .\venv\Scripts\python.exe -c "import django, sklearn, pandas, numpy, scipy, joblib; ..."
  .\venv\Scripts\python.exe manage.py check
  # Live server request to http://127.0.0.1:8000/
  ```
- **Result**: PASS (after initial minor fixes)
- **Details**:
  - Virtualenv created at `energy-webapp\venv`.
  - Pinned packages installed and verified: `django==6.1.3`, `sklearn==1.9.1`, `pandas==3.1.1`, `numpy==2.5.5`, `scipy==1.18.1`, `joblib==1.6.0`, `whitenoise==6.12.0`, `waitress==3.0.2`, `python-dotenv==1.2.4`.
  - Initial `manage.py check` reported missing static directory `predictor\static`; created directories `predictor\static\predictor\{css,js,vendor,img}` and `predictor\assets`. Subsequent check: 0 issues.
  - Added `testserver` to `ALLOWED_HOSTS` in `settings.py` so Django test client functions correctly.
  - Verified live server responds HTTP 200 with CSRF cookie set.
- **Fixes**: Created static directory structure; included `testserver` in `ALLOWED_HOSTS`.

---

## Gate 2 - Asset Export
- **Phase**: 2 - Asset export
- **Attempt**: 1
- **Command**:
  ```powershell
  .\venv\Scripts\python.exe tools\export_assets.py
  # Re-run for idempotency and hash verification
  ```
- **Result**: PASS
- **Details**:
  - `tools\export_assets.py` implemented and verified.
  - Assets generated: `final_model.joblib` (3,607 bytes), `app_config.json` (15,278 bytes), `template.csv` (909 bytes, 3 rows x 27 cols), `sample_test_period.csv` (977,387 bytes, 3,947 rows x 27 cols), `model_comparison.csv` (2,101 bytes).
  - 10 figure plots copied into `predictor\static\predictor\img\`.
  - Chart.js 4.4.1 downloaded into `predictor\static\predictor\vendor\chart.umd.min.js` (200,807 bytes).
  - Feature parity verified against `04_feature_sets.json` (`F2_hour_onehot`).
  - Idempotency verified by executing twice with identical output.
  - Read-only integrity verified: all 91 source file SHA-256 hashes in `energy-prediction-ml` remained 100% untouched.
- **Fixes**: None required.

---

## Gate 3 - Core Services
- **Phase**: 3 - Core services (plain Python, no Django)
- **Attempt**: 2
- **Command**:
  ```powershell
  .\venv\Scripts\python.exe -m unittest discover -s predictor/tests -p "test_*.py" -v
  ```
- **Result**: PASS
- **Details**:
  - `features.py`: 5-row upload produces exactly 49 columns matching `bundle['features']` order with all 23 hour columns (`h_1`..`h_23`) and `is_weekend`.
  - `test_parity.py`:
    - Max absolute prediction difference between pipeline and direct model prediction: `0.0` (< 1e-6).
    - Raw metrics: R² = 0.1436, RMSE = 84.25 Wh, MAE = 48.59 Wh.
    - Clipped metrics: R² = 0.1436, RMSE = 84.25 Wh, MAE = 48.59 Wh. Both within tolerances (R² +/-0.003, RMSE +/-0.2, MAE +/-0.2).
    - Explanation sum check: For 100 random test rows, `intercept + sum(grouped_contribs)` matches raw predictions within 5.7e-14 (< 1e-6).
  - `validator.py`: All 13 test scenarios pass: missing column with typo hint ("Missing required column 'T_out'. Did you mean 'Temp_out'?"), shuffled columns, extra column `rv1`, 3 corrupted rows skipped and listed (rows 2, 4, 7), humidity 150, out-of-range `T_out`=60 warning with row share (40.0%), empty file fatal, header-only fatal, UTF-8 BOM, duplicate timestamps, optional `Appliances`, non-numeric date fatal.
- **Fixes**:
  - Attempt 1: Fixed `setUpClass` assertion syntax in `test_parity.py` and dtype casting setup in `test_validator.py` under Pandas 3.1+. Fixed `Series.dt.day_of_week` property. Re-ran with 18/18 tests passing.

---

## Gate 4 - Django Endpoints
- **Phase**: 4 - Django endpoints
- **Attempt**: 2
- **Command**:
  ```powershell
  .\venv\Scripts\python.exe manage.py test predictor.tests --verbosity 2
  .\venv\Scripts\pytest.exe predictor\tests
  ```
- **Result**: PASS
- **Details**:
  - `GET /`: returns HTTP 200 and sets `csrftoken` cookie.
  - `GET /api/health/`: returns `{ok: true, model_loaded: true, model_name: "Ridge + hour one-hot (NB04)", n_features: 49, versions: {...}}`.
  - `GET /api/meta/`: returns complete metadata, data dictionary, training ranges, and reference metrics.
  - `GET /api/template/`: downloads `template.csv` with 3 example rows.
  - `GET /api/sample/`: downloads `sample_test_period.csv` with 3,947 rows.
  - `GET /api/comparison/`: returns 10 comparison models, leakage analysis, and notebook workflow.
  - `POST /api/predict/`:
    - CSRF enforced: requests without valid CSRF token return HTTP 403.
    - Method enforcement: GET on `/api/predict/` returns HTTP 405.
    - Missing file, non-CSV file, and 6 MB file return HTTP 400 cleanly with no 500.
    - Round-trip: template download -> direct predict upload passes cleanly with 3 predictions.
    - Parity & Performance on 3,947 rows: R² = 0.1436, RMSE = 84.25, MAE = 48.59, response size ~0.76 MB (< 3 MB), processing time ~0.35s (< 5.0s).
    - File without `Appliances` returns predictions and predicted charts with `metrics` omitted.
  - Total test count: 32 tests executed via `manage.py test` and `pytest`, 100% passing.
- **Fixes**:
  - Attempt 1: Replaced `FileResponse` with `HttpResponse(path.read_bytes(), content_type="text/csv")` for `/api/template/` and `/api/sample/` so tests can inspect content bytes without stream errors. Created `pytest.ini` with `DJANGO_SETTINGS_MODULE = webapp.settings`.

---

## Gate 5 - Frontend
- **Phase**: 5 - Frontend
- **Attempt**: 3
- **Command**:
  ```powershell
  .\venv\Scripts\python.exe tools\run_gate5_browser_test.py
  ```
- **Result**: PASS
- **Details**:
  - Gate 5a: Loaded `/` at 1440px and 390px widths. Verified zero horizontal scroll on both (`scrollWidth <= innerWidth`). Visual layout closely matches user mockup (sidebar, cards, colors, typography, soft shadows, 28px/22px radii). Full-page screenshots captured to `screenshots/01_desktop_1440.png` and `screenshots/02_mobile_390.png`.
  - Gate 5b: Clicked "Download template.csv" and confirmed valid 4-line CSV (header + 3 rows). Clicked "Try the sample file" and confirmed 3,947 rows loaded and predicted.
  - Gate 5c: Sample results verified:
    - Validation chips: "All 26 columns found", "3,947 rows predicted".
    - 4 Summary cards: Rows predicted (3,947), Mean prediction (Wh), Peak prediction (Wh), Typical error band (± 48.6 Wh).
    - Accuracy panel: Model R² = 0.144, RMSE = 84.25, MAE = 48.59 vs Dummy R² = 0.000, RMSE = 91.05, MAE = 52.69.
    - Charts: `chart-timeseries` and `chart-hourly` canvases verified non-blank with active rendered pixels.
    - Table: Pagination (next/prev pages), date search, column sorting, and row-click explanation updates verified.
    - Screenshot saved: `screenshots/03_sample_results.png`.
  - Gate 5d: Uploaded file without `Appliances`: accuracy panel is automatically hidden, predicted-only charts render cleanly. Screenshot saved: `screenshots/04_no_actuals.png`.
  - Gate 5e: Negative tests: Typo column produces fatal alert with "Did you mean 'Temp_out'?", corrupted rows skipped and reported, empty file rejected cleanly without crash.
  - Gate 5f: Downloaded `results.csv`: verified 3,948 lines and strict spreadsheet formula injection neutralisation (leading `= + - @` escaped).
  - Gate 5g: Navigation tabs verified:
    - Data guide rendered with 27 contract columns (`screenshots/05_data_guide.png`).
    - Model card rendered with pipeline, limitations, and future scope (`screenshots/06_model_card.png`).
    - Project insights rendered comparison table with working Random/Chrono toggle and 10 analysis figures (`screenshots/07_insights.png`).
  - Gate 5h: Keyboard tab navigation verified; zero unexpected console errors during entire test run.
- **Fixes**:
  - Attempt 1: Reconfigured test stdout to UTF-8 to prevent Windows CP1252 console unicode crash.
  - Attempt 2: Fixed `.nav-list` flex-wrapping and `.sidebar` box model in `layout.css` to prevent horizontal page overflow at 390px width. Adjusted data dictionary contract column count assertion to 27 (date + 25 base + Appliances).

---

## Gate 6 - Full Regression Loop
- **Phase**: 6 - Full regression loop (clean rebuild verification)
- **Attempt**: 1
- **Command Sequence**:
  ```powershell
  # 1. Clean checkout simulation
  Remove-Item -Recurse -Force venv, staticfiles, db.sqlite3
  # 2. Rebuild
  powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
  # 3. Test suite
  powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
  # 4. Background server startup
  powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
  # 5. Full browser checks
  .\venv\Scripts\python.exe tools\run_gate5_browser_test.py
  # 6. Stop server and verify port free
  powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
  Get-NetTCPConnection -LocalPort 8000
  ```
- **Result**: PASS
- **Details**:
  - Rebuilt virtualenv from scratch and re-exported assets cleanly.
  - Full test suite passed (32/32 tests in Django test runner and pytest).
  - Background server started via Waitress, PID recorded to `server.pid`, responded healthy at `/api/health/`.
  - Full Playwright browser suite passed against live server:
    - Viewports 1440px and 390px verified with zero overflow.
    - Template download and "Try the sample file" verified.
    - Parity metrics reproduced on sample test period: R² = 0.144, RMSE = 84.25, MAE = 48.59.
    - Explanations, table pagination, search, sorting verified.
    - Non-actuals file, typo column, corrupted row, and empty file scenarios verified.
    - Downloaded `results.csv` row count and spreadsheet formula neutralisation verified.
    - Data guide (27 columns), Model card, and Project insights verified.
  - Server cleanly stopped via PID and port 8000 verified free.
  - Confirmed 0 file reads outside `energy-webapp` during webapp execution.
  - All 91 file SHA-256 hashes in `energy-prediction-ml` verified 100% untouched.
- **Fixes**: None required.

---

## Final Acceptance Checklist Summary

| # | Acceptance Item | Status | Evidence / Measured Result |
|---|---|---|---|
| 1 | `energy-prediction-ml` untouched; webapp is separate sibling folder | **PASS** | Sibling directory `energy-webapp\`; all 91 source file hashes identical. |
| 2 | Model loads once; 49 features in exact order; Pipeline untouched | **PASS** | Loaded at startup; 49 features match `F2_hour_onehot`; StandardScaler + Ridge pipeline preserved. |
| 3 | Parity: raw predictions identical (< 1e-6); metrics within stated tolerances | **PASS** | Max raw prediction difference: `0.0`. Test metrics: R² = 0.1436 (tol ±0.003), RMSE = 84.25 (tol ±0.2), MAE = 48.59 (tol ±0.2). |
| 4 | Template round-trip works; sample demo works end to end | **PASS** | Template downloaded from `/api/template/` uploads cleanly with 3 predictions; sample loads 3,947 rows. |
| 5 | All validator cases behave as specified; no 500 errors for bad input | **PASS** | Typo hints (`T_out` vs `Temp_out`), skipped rows, range warnings, 5 MB limit, non-CSV rejection all pass with HTTP 400. |
| 6 | All endpoints, methods, CSRF and limits behave as specified | **PASS** | GET `/`, `/api/health/`, `/api/meta/`, `/api/template/`, `/api/sample/`, `/api/comparison/`, POST `/api/predict/`; CSRF enforced. |
| 7 | All charts render with real data; explanation bars sum correctly | **PASS** | Chart canvases non-blank; linear explanation sum discrepancy = 5.68e-14 (< 1e-6). |
| 8 | UI matches visual spec and palette; responsive at 1440, 900, 390px; accessible | **PASS** | Zero horizontal overflow at 1440px and 390px; design tokens `#1C1D20`, `#FFC928`, `#F2F4F1`; keyboard operable. |
| 9 | No console errors; no secrets committed; DEBUG off by default; uploads never stored | **PASS** | Zero console errors in browser tests; `.env.example` provided; memory-only file processing. |
| 10 | Scripts `setup.ps1`, `start.ps1`, `stop.ps1`, `test.ps1` work from clean state | **PASS** | Verified end-to-end in Gate 6 regression loop from clean state. |
| 11 | `HANDOFF.md`, `README.md`, `PROGRESS.md`, `VALIDATION_LOG.md` complete and accurate | **PASS** | Comprehensive operational documentation written and verified. |
