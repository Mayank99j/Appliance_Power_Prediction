# Energy WebApp - Operational Handoff Guide

## 1. What Was Built
An autonomous, production-ready Django web application that serves a trained Ridge Regression model to predict 10-minute household appliance energy use (in Wh) from sensor and weather observations. The application is completely isolated from the training repository, loading all weights, metadata, and figures from local asset bundles. It features a responsive interface matching the design specification, real-time feature attribution, and interactive diagnostic charts.

### Final Folder Structure
```text
energy-webapp\
├── manage.py                          # Django management script
├── pytest.ini                         # Pytest configuration
├── requirements.txt                   # Production pinned dependencies
├── requirements-dev.txt               # Development & browser test dependencies
├── .env.example                       # Template for environment configuration
├── .env                               # Local environment variables
├── .gitignore                         # Git exclusion rules
├── README.md                          # Quick start overview
├── PROGRESS.md                        # Phase checklist and architectural assumptions
├── VALIDATION_LOG.md                  # Detailed verification history for Gates 0–6
├── HANDOFF.md                         # This operational manual
├── tools\
│   ├── export_assets.py               # Standalone asset export script (reads ML repo)
│   └── run_gate5_browser_test.py      # Automated Playwright browser verification suite
├── scripts\
│   ├── setup.ps1                      # Rebuilds venv, installs packages, exports assets, collectstatic
│   ├── start.ps1                      # Background production startup via Waitress with health check
│   ├── stop.ps1                       # Process termination via PID with fallback port cleanup
│   └── test.ps1                       # Full automated test suite (Django runner + pytest)
├── webapp\                            # Django core configuration
│   ├── __init__.py
│   ├── settings.py                    # Production-ready settings (WhiteNoise, memory limits, CSRF)
│   ├── urls.py                        # Root URL routing
│   ├── wsgi.py                        # WSGI entrypoint for Waitress
│   └── asgi.py                        # ASGI entrypoint
└── predictor\                         # Prediction application
    ├── __init__.py
    ├── apps.py                        # Startup model bundle loader
    ├── urls.py                        # API and view routes
    ├── views.py                       # Thin HTTP layer
    ├── services\                      # Pure Python domain logic (zero Django dependencies)
    │   ├── __init__.py
    │   ├── config.py                  # In-memory cached configuration loader
    │   ├── validator.py               # CSV physical bounds & schema validator
    │   ├── features.py                # 49-feature transformer (25 base + h_1..h_23 + is_weekend)
    │   ├── predictor.py               # Model execution and summary aggregator
    │   ├── explain.py                 # Linear feature attribution (Time of Day grouped)
    │   ├── evaluate.py                # Accuracy benchmarking against Dummy baseline
    │   └── charts.py                  # Downsampling (<2000 pts) and distribution generator
    ├── assets\                        # Self-contained model assets
    │   ├── final_model.joblib         # Serialized StandardScaler + Ridge pipeline
    │   ├── app_config.json            # Reference metrics, ranges, and dictionary
    │   ├── template.csv               # 3-row example CSV
    │   ├── sample_test_period.csv     # Full 3,947-row test window with actuals
    │   └── model_comparison.csv       # Candidate model benchmarks
    ├── templates\predictor\
    │   └── index.html                 # Single-page UI template
    ├── static\predictor\
    │   ├── css\ (tokens.css, base.css, layout.css, components.css)
    │   ├── js\  (main.js, api.js, upload.js, render.js, charts.js, table.js, explain.js, pages.js)
    │   ├── vendor\ (chart.umd.min.js - pinned v4.4.1)
    │   └── img\ (10 exported EDA and diagnostic plots)
    └── tests\
        ├── __init__.py
        ├── test_features.py           # Feature transformer unit tests
        ├── test_validator.py          # CSV edge case and validation tests
        ├── test_parity.py             # Mathematical parity & metric reproduction
        ├── test_api.py                # HTTP status, CSRF, and payload verification
        └── test_template_roundtrip.py # End-to-end download-to-predict integration test
```

---

## 2. Environment Facts
- **Python Version:** `3.14.7` (Windows 64-bit AMD64)
- **Pinned Dependencies (`requirements.txt`):**
  - `scikit-learn==1.9.1`
  - `pandas==3.1.1`
  - `numpy==2.5.5`
  - `scipy==1.18.1`
  - `joblib==1.6.0`
  - `Django==6.1.3`
  - `whitenoise==6.12.0`
  - `waitress==3.0.2`
  - `python-dotenv==1.2.4`
- **Development Dependencies (`requirements-dev.txt`):**
  - `pytest==9.2.0`
  - `pytest-django==4.12.0`
  - `playwright==1.58.0`
- **Why ML versions are strictly pinned:** Scikit-learn pipelines and Joblib serialization rely on exact binary class structures. Deserializing pickled models across mismatched minor versions of scikit-learn, numpy, or scipy can cause silent numerical drift, broken transform steps, or unpickling crashes.

---

## 3. One-Time Setup (PowerShell)

### Automated Setup
Open Windows PowerShell and run:
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

### Manual Setup (Step-by-Step)
```powershell
# 1. Open directory
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"

# 2. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# 4. Export assets from read-only ML project
python tools\export_assets.py

# 5. Collect static assets
python manage.py collectstatic --noinput

# 6. Create environment file if missing
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}
```

---

## 4. Run Commands

### Development Server (Django Runserver)
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### Background Production Server (Waitress via PowerShell Script)
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

### Foreground Production Server (Waitress Directly)
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
.\venv\Scripts\waitress-serve.exe --listen=127.0.0.1:8000 webapp.wsgi:application
```

**Target URL:** Open `http://127.0.0.1:8000/` in any modern web browser.

---

## 5. Stop Commands

### Foreground Processes (runserver or waitress-serve)
Press `Ctrl + C` in the active terminal window.

### Background Server (Scripted)
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

### Manual Fallback (Free Port 8000)
```powershell
# Find and terminate process occupying port 8000
$conn = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($conn) {
    Stop-Process -Id $conn.OwningProcess -Force
    Write-Host "Killed process holding port 8000: $($conn.OwningProcess)"
}
```

---

## 6. Test Commands

### Run Full Test Suite
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

### Run Django Test Runner Alone
```powershell
.\venv\Scripts\python.exe manage.py test predictor.tests --verbosity 2
```

### Run Pytest Alone
```powershell
.\venv\Scripts\pytest.exe predictor\tests
```

### Run Parity Tests Specifically
```powershell
.\venv\Scripts\python.exe -m unittest predictor.tests.test_parity -v
```

### Run Automated Headless Browser Suite (Playwright)
```powershell
.\venv\Scripts\python.exe tools\run_gate5_browser_test.py
```

---

## 7. How to Refresh the Model
When the upstream ML team retrains the model in `energy-prediction-ml`:
```powershell
cd "d:\Semester 5\Machine learning\Course Project\energy-webapp"

# 1. Re-export updated weights, configuration, and comparison tables
.\venv\Scripts\python.exe tools\export_assets.py

# 2. Re-collect static assets (in case figures were updated)
.\venv\Scripts\python.exe manage.py collectstatic --noinput

# 3. Verify mathematical parity and regression suite against updated bundle
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

---

## 8. Endpoint Table & cURL Examples

| Method | URL | Description | Response Shape |
|---|---|---|---|
| `GET` | `/` | Web application UI | HTML document with CSRF cookie set |
| `GET` | `/api/health/` | Service health & model status | `{ok, model_loaded, model_name, n_features, versions}` |
| `GET` | `/api/meta/` | Model card, dictionary, ranges | `{ok, model_card, data_dictionary, training_ranges, ...}` |
| `GET` | `/api/template/` | Download CSV template | `text/csv` attachment (header + 3 rows) |
| `GET` | `/api/sample/` | Download test period sample | `text/csv` attachment (header + 3,947 rows) |
| `GET` | `/api/comparison/` | Benchmarks & leakage table | `{ok, models, leakage, workflow, figures}` |
| `POST` | `/api/predict/` | Predict energy from CSV | `{ok, validation, summary, predictions, charts, metrics?, explanations}` |

### Example `curl.exe` Calls

#### 1. Check Service Health
```powershell
curl.exe -s http://127.0.0.1:8000/api/health/
```

#### 2. Download Template CSV
```powershell
curl.exe -s -O -J http://127.0.0.1:8000/api/template/
```

#### 3. Predict via Multipart Upload with CSRF Cookie
```powershell
# Step A: Request root URL to extract fresh CSRF token into cookies.txt
curl.exe -s -c cookies.txt http://127.0.0.1:8000/ > $null
$csrf = (Select-String -Path cookies.txt -Pattern "csrftoken\s+(\S+)").Matches.Groups[1].Value

# Step B: POST CSV file with X-CSRFToken header
curl.exe -s -b cookies.txt -H "X-CSRFToken: $csrf" `
    -F "file=@predictor/assets/template.csv" `
    http://127.0.0.1:8000/api/predict/
```

---

## 9. CSV Contract & Validation Rules

### Required Columns (Case, Space, and Underscore Insensitive)
- `date`: `YYYY-MM-DD HH:MM:SS` (parsed automatically, used to derive 23 hour dummies and weekend flag)
- `lights`: Sub-metered light fixtures energy (Wh, $\ge 0$)
- Indoor temperatures (all in °C): `T1` (kitchen), `T2` (living), `T3` (laundry), `T4` (office), `T5` (bathroom), `T6` (north exterior), `T7` (ironing), `T8` (teenager), `T9` (parents)
- Indoor relative humidities (all in %, bounded [0, 100]): `RH_1` through `RH_5`, `RH_7` through `RH_9`, and `RH_6` (north exterior)
- Weather station observations: `T_out` (°C), `Press_mm_hg` (mm Hg), `RH_out` (% [0, 100]), `Windspeed` (m/s $\ge 0$), `Visibility` (km $\ge 0$), `Tdewpoint` (°C)
- **Optional Target:** `Appliances` (actual energy use in Wh). When provided, model and Dummy baseline accuracy metrics are computed automatically.

### Validation Logic
- **FATAL (HTTP 400, prediction aborted):** Missing file, non-CSV format, empty file or header only, file exceeding 5 MB, row count exceeding 20,000, missing required columns (with intelligent "did you mean ...?" suggestions for typos), entirely unparseable dates, zero valid rows remaining.
- **ROW ERRORS (row skipped & reported, other rows predicted):** Missing or non-numeric sensor reading, unparseable date, humidity outside [0, 100], negative windspeed/visibility/lights, non-finite values (NaN/inf).
- **WARNINGS (predict anyway):** Values outside the training range (percentage share of affected rows reported), duplicate timestamps, uncontracted extra columns (e.g. `rv1`, `rv2`), dates extending outside the 4.5-month study window, datasets exceeding 5,000 rows (explanations calculated on first 5,000).

---

## 10. Validation Results Summary (from `VALIDATION_LOG.md`)

| # | Acceptance Criterion | Result | Evidence / Measured Performance |
|---|---|---|---|
| 1 | `energy-prediction-ml` untouched; webapp is separate sibling folder | **PASS** | Sibling directory `energy-webapp\`; all 91 source file SHA-256 hashes 100% identical. |
| 2 | Model loads once; 49 features in exact order; Pipeline untouched | **PASS** | Loaded at startup; 49 features match `F2_hour_onehot`; StandardScaler + Ridge pipeline preserved. |
| 3 | Parity: raw predictions identical (< 1e-6); metrics within stated tolerances | **PASS** | Max raw prediction diff: `0.0` (bitwise identical). Test metrics: R² = 0.1436 (tol ±0.003), RMSE = 84.25 (tol ±0.2), MAE = 48.59 (tol ±0.2). |
| 4 | Template round-trip works; sample demo works end to end | **PASS** | Template downloaded from `/api/template/` uploads cleanly with 3 predictions; sample demo loads 3,947 rows. |
| 5 | All validator cases behave as specified; no 500 errors for bad input | **PASS** | Typo hints (`T_out` vs `Temp_out`), skipped rows, range warnings, 5 MB limit, non-CSV rejection all pass with HTTP 400. |
| 6 | All endpoints, methods, CSRF and limits behave as specified | **PASS** | GET `/`, `/api/health/`, `/api/meta/`, `/api/template/`, `/api/sample/`, `/api/comparison/`, POST `/api/predict/`; CSRF enforced. |
| 7 | All charts render with real data; explanation bars sum correctly | **PASS** | Canvases have active rendered pixels; linear explanation sum discrepancy = 5.68e-14 (< 1e-6). |
| 8 | UI matches visual spec and palette; responsive at 1440, 900, 390px; accessible | **PASS** | Zero horizontal overflow at 1440px and 390px; design tokens `#1C1D20`, `#FFC928`, `#F2F4F1`; keyboard operable. |
| 9 | No console errors; no secrets committed; DEBUG off by default; uploads never stored | **PASS** | Zero console errors in browser tests; `.env.example` provided; memory-only file processing. |
| 10 | Scripts `setup.ps1`, `start.ps1`, `stop.ps1`, `test.ps1` work from clean state | **PASS** | Verified end-to-end in Gate 6 regression loop from clean state. |
| 11 | `HANDOFF.md`, `README.md`, `PROGRESS.md`, `VALIDATION_LOG.md` complete and accurate | **PASS** | Comprehensive operational documentation written and verified. |

---

## 11. Known Limitations & Honest Model Caveats
1. **Low R² (~0.14):** The model explains approximately 14.4% of variance on unseen future data. 85.6% of short-term variance is unobserved appliance switching behavior.
2. **Cannot Predict Individual Spikes:** The model captures baseline diurnal patterns by time of day, but misses sharp, discretionary spikes (e.g., washing machines, electric kettles, ovens).
3. **Distribution Shift:** The dataset spans 4.5 months (January 11 to May 27, 2016). The test window (May) is significantly warmer than the training window; sensor readings outside training bounds extrapolate linearly.
4. **Internal Load Collinearity:** The `lights` feature represents an internal sub-metered electricity load rather than an environmental observation.

---

## 12. Troubleshooting Guide

### 1. Scikit-Learn Pickle Deserialization Error
- **Symptom:** `ModuleNotFoundError: No module named 'numpy._core'` or `ValueError: node array from the pickle has an incompatible dtype`.
- **Cause:** Python virtual environment has a different scikit-learn or numpy version than `energy-prediction-ml\venv`.
- **Solution:** Re-run `pip install -r requirements.txt` to enforce `scikit-learn==1.9.1`, `pandas==3.1.1`, and `numpy==2.5.5`.

### 2. Port 8000 Already in Use
- **Symptom:** `waitress: Serving failed: [Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`.
- **Solution:** Run `powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1` or run:
  ```powershell
  $p = (Get-NetTCPConnection -LocalPort 8000).OwningProcess; if ($p) { Stop-Process -Id $p -Force }
  ```

### 3. Missing Exported Assets
- **Symptom:** `FileNotFoundError: Assets not found in predictor/assets`.
- **Solution:** Run `.\venv\Scripts\python.exe tools\export_assets.py`.

### 4. PowerShell Execution Policy Restriction
- **Symptom:** `File ...ps1 cannot be loaded because running scripts is disabled on this system`.
- **Solution:** Append `-ExecutionPolicy Bypass` when executing scripts, e.g.:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
  ```

### 5. Static Files Not Loading in Production (Waitress)
- **Symptom:** CSS or vendor JS fails to load (HTTP 404).
- **Solution:** Re-collect static assets using `.\venv\Scripts\python.exe manage.py collectstatic --noinput`.

---

## 13. Optional Cloud Deployment Notes (Render / Railway)
- For Linux container or platform deployments (e.g. Render, Railway, Fly.io, Heroku):
  1. Add `gunicorn==23.0.0` to `requirements.txt`.
  2. Set start command to `gunicorn webapp.wsgi:application --bind 0.0.0.0:$PORT --workers 2`.
  3. Set environment variable `DEBUG=False`.
  4. Generate and configure a unique `SECRET_KEY`.
  5. WhiteNoise is already configured to serve compressed static assets directly from WSGI.
