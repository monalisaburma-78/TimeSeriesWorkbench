# TimeSeriesAIStudio

An end-to-end **Time Series AI platform** supporting Forecasting, Regression,
Classification, and Anomaly Detection — with a dbt-powered SQL transformation
engine, a plugin-based ML architecture, and a Streamlit desktop UI.

> **Status: architecture scaffold only.** This repository currently contains the
> complete production-grade project structure — interfaces, abstract base
> classes, placeholders, and documentation. **No algorithms are implemented
> yet.** It is designed for incremental, module-by-module development.

---

## Highlights

- **Clean, layered architecture** (Presentation → Application → Domain →
  Data / dbt / ML → Infrastructure) with dependencies pointing inward.
- **Plugin system** for preprocessing, feature engineering, models, metrics,
  explainers, visualizations, reports and exporters — add capabilities without
  touching existing code (Open/Closed).
- **dbt hidden behind the UI**: the app auto-generates dbt SQL models from the
  user's preprocessing choices. Users never touch dbt.
- **Single unified pipeline** for both file uploads and SQL sources; the ML
  engine always consumes the dbt-transformed feature dataset.
- **Warehouse-agnostic**: SQLite by default, architected for PostgreSQL, MySQL,
  SQL Server, Snowflake, BigQuery and Databricks.

See [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) for
the full design.

---

## Tech stack

Python 3.12+ · Streamlit · Pandas · NumPy · scikit-learn · TensorFlow/Keras ·
XGBoost · LightGBM · CatBoost · Prophet · StatsForecast · Plotly · SQLAlchemy ·
SQLite · dbt-core · PyArrow · Joblib

---

## Project layout

```
TimeSeriesAIStudio/
├── src/tsaistudio/
│   ├── presentation/        # Presentation Layer — Streamlit pages, components, state
│   ├── application/         # Application Layer — services, pipelines, orchestration, DTOs
│   ├── domain/              # Business Logic — entities, value objects, enums, interfaces (ports)
│   ├── data/                # Data Layer — ingestion, validation, profiling, EDA, sources, repos
│   ├── preprocessing/       # Missing-value, outlier & feature-engineering engines (plugins)
│   ├── dbt_layer/           # dbt Transformation Layer (project mgr, model gen, runner, adapters)
│   ├── ml/                  # ML Layer — engine, models, tuning, evaluation, explainability, registry
│   ├── visualization/       # Forecast & diagnostic visualization
│   ├── reporting/           # Report generation
│   ├── export/              # Export engine
│   ├── plugins/             # Plugin architecture core (base, registry, loader)
│   └── infrastructure/      # Config, logging, exceptions, DI, persistence, utils
├── dbt_project/             # dbt project (models auto-generated at runtime)
├── configs/                 # Non-secret YAML configuration
├── docs/                    # Architecture docs & ADRs
├── examples/                # Usage examples (later)
├── sample_datasets/         # Bundled example data (later)
├── models/                  # Saved model artifacts (gitignored)
├── outputs/                 # Reports, forecasts, exports, local DB (gitignored)
├── assets/                  # Static assets (images, styles)
├── scripts/                 # Dev/ops helper scripts
├── logs/                    # Log files (gitignored)
├── tests/                   # unit / integration / fixtures
├── requirements.txt
├── pyproject.toml
├── .env.example
└── .gitignore
```

Every module folder contains an `__init__.py`, and the extensible ones are
defined via interfaces + abstract base classes so they can be built
independently.

---

## Getting started (development)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Unix: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Sanity-check that the scaffold imports cleanly:

```bash
python -c "import tsaistudio; print('ok')"
```

Running the app (once the UI is implemented):

```bash
streamlit run src/tsaistudio/presentation/app.py
```

---

## Architecture principles

SOLID · Clean Architecture · Dependency Inversion · Separation of Concerns ·
Plugin-based extensibility · Configuration/logging/exceptions centralized in the
infrastructure layer.

## Roadmap

Development proceeds module-by-module in the order listed in
[`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) §6.

## License

Proprietary (placeholder — update before distribution).
