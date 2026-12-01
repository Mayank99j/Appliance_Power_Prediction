# Energy WebApp - Progress & Live Checklist

## Assumptions
1. **Python Environment**: System Python and ML project virtual environment both use Python 3.14.7 on Windows. The webapp virtual environment at `energy-webapp\venv` will use this exact interpreter.
2. **ML Library Versions**: To avoid pickle deserialization and numerical parity issues across versions, `scikit-learn==1.9.1`, `pandas==3.1.1`, `numpy==2.5.5`, `scipy==1.18.1`, and `joblib==1.6.0` are strictly pinned to match `energy-prediction-ml\venv`.
3. **Web Stack Versions**: The latest stable Django supporting Python 3.14 (`Django==6.1.3`), `whitenoise==6.12.0`, and `waitress==3.0.2` will be used for production serving on Windows.
4. **Offline Vendor Assets**: Chart.js v4.4.1 UMD build will be placed in `static\predictor\vendor\chart.umd.min.js` to enable fully offline operation.
5. **No Database Models**: Django uses default SQLite settings without any application models (`no migrations/no db tables required for predictions`), processing uploads strictly in memory.

---

## Environment & Model Facts (Phase 0 Discovery)
- **Python Version**: 3.14.7
- **scikit-learn**: 1.9.1
- **pandas**: 3.1.1
- **numpy**: 2.5.5
- **scipy**: 1.18.1
- **joblib**: 1.6.0
- **Model Bundle Keys**: `['name', 'model', 'features']`
- **Model Name**: `Ridge + hour one-hot (NB04)`
- **Model Pipeline**: `Pipeline([('scaler', StandardScaler()), ('model', Ridge(alpha=3162.2776601683795))])`
- **Features (49 total)**:
  - 25 base columns: `lights`, `T1`..`T9`, `RH_1`..`RH_9`, `T_out`, `Press_mm_hg`, `RH_out`, `Windspeed`, `Visibility`, `Tdewpoint`
  - 23 hour one-hot columns: `h_1`..`h_23` (baseline `h_0` dropped)
  - 1 weekend indicator: `is_weekend` (1 if day_of_week >= 5 else 0)
- **Feature Order Match**: Matches `04_feature_sets.json` (`F2_hour_onehot`) exactly.
- **Reference Metrics (Chronological 80/20 Test Window, 3,947 rows)**:
  - Model: R² = 0.1436, RMSE = 84.2484 Wh (~84.25), MAE = 48.5922 Wh (~48.59)
  - Dummy (Predict Training Mean = 98.024 Wh): R² = -0.0003 (~0.000), RMSE = 91.05 Wh, MAE = 52.68 Wh (~52.69)
- **Linear Explanation Property**: Verified `raw_pred == intercept + sum(coef_j * ((x_j - mean_j) / scale_j))` within 5.7e-14 (< 1e-6 tolerance).

---

## Phase Checklist
- [x] **Phase 0 - Discovery**: Inspect ML project, verify bundle, pipeline, 49 features, versions. GATE 0 PASSED.
- [x] **Phase 1 - Scaffold and Environment**: Create folder structure, virtualenv, requirements, Django project `webapp`, app `predictor`, scripts, settings. GATE 1 PASSED.
- [x] **Phase 2 - Asset Export**: `tools\export_assets.py` to export model, app_config.json, CSVs, figures. GATE 2 PASSED.
- [x] **Phase 3 - Core Services**: Services (`features.py`, `validator.py`, `predictor.py`, `explain.py`, `evaluate.py`, `charts.py`) and unit tests. GATE 3 PASSED.
- [x] **Phase 4 - Django Endpoints**: Views, URLs, model caching in `apps.py`, API tests, template roundtrip. GATE 4 PASSED.
- [x] **Phase 5 - Frontend**: UI matching visual spec image, responsive design, Chart.js visualizations, explanations, accessibility. GATE 5 PASSED.
- [x] **Phase 6 - Full Regression Loop**: setup -> test -> start -> browser checks -> stop, isolation check, acceptance checklist. GATE 6 PASSED.
- [x] **Handoff**: Write comprehensive `HANDOFF.md`.
