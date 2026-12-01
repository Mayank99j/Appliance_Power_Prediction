# Appliance Energy Prediction Web Application

An autonomous, production-grade Django web application that serves a trained Ridge Regression model to predict 10-minute household appliance energy consumption from the UCI Appliances Energy Prediction dataset.

---

## Quick Start (PowerShell)

```powershell
# 1. Navigate to the web application directory
cd "Course Project\energy-webapp"

# 2. Automated one-click setup (creates venv, installs dependencies, exports assets, collects static files)
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1

# 3. Run test suite
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1

# 4. Start background production server (Waitress)
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1

# 5. Open browser at http://127.0.0.1:8000/
# 6. Stop server
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

---

## Key Features
- **Zero Runtime Dependencies on ML Repo:** Standalone execution once assets are exported into `predictor\assets\`.
- **Exact Numerical Parity:** Raw predictions match the ML model bundle with float bitwise parity (`max_diff = 0.0`), reproducing reference test metrics: R² = 0.1436, RMSE = 84.25 Wh, MAE = 48.59 Wh.
- **Explainable Linear ML:** Instant feature contribution waterfall for every uploaded row, grouping 23 hour dummies into a single "Time of day" factor.
- **Robust Validation Pipeline:** Handles UTF-8 BOM, missing/shuffled columns, corrupt data, physical sensor bounds, and provides "did you mean ...?" hints for column typos.
- **Complete Visual Parity:** Custom interface matching the design specification with Chart.js timeseries, diurnal profiles, error distributions, and CSV export with formula injection prevention.

For comprehensive operational documentation, copy-paste terminal commands, and API details, see **[HANDOFF.md](HANDOFF.md)**.
