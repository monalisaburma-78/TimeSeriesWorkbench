# Data Ingestion module

Loads datasets from **CSV, Excel (.xlsx/.xls), Parquet, SQLite, and any
SQLAlchemy-reachable database** into one standardized return object. Cloud
storage is intentionally out of scope for now.

Location: `src/tsaistudio/data/ingestion/`.

## Quick start

```python
from tsaistudio.data.ingestion import IngestionService

service = IngestionService()

# Files (loader chosen automatically by extension)
ds = service.load_file("data/sales.csv", datetime_columns=["order_date"], target_column="units")
ds = service.load_file("data/sales.xlsx", options={"sheet_name": "Q1"})
ds = service.load_file("data/sales.parquet")

# SQL (SQLite specialized; generic SQLAlchemy for everything else)
ds = service.load_sql("sqlite:///app.db", table="sales")
ds = service.load_sql("postgresql://u:p@host/db", query="SELECT * FROM sales")

# Inspect the standardized result
ds.dataframe            # pandas.DataFrame
ds.row_count, ds.column_count
ds.schema               # per-column dtype + inferred logical type + nullability
ds.datetime_columns     # auto-detected
ds.inferred_frequency   # e.g. "D", "MS", or None
ds.source               # provenance: type, location, size, encoding, query/table
ds.metadata             # memory, null counts, dtype counts, duplicate columns
ds.to_domain_dataset()  # project to the pure-metadata domain entity
```

## The standardized return object — `LoadedDataset`

| Field                | Description                                            |
| -------------------- | ------------------------------------------------------ |
| `dataframe`          | The loaded `pandas.DataFrame`                           |
| `metadata`           | `DatasetMetadata` (rows, cols, memory, nulls, dtypes)  |
| `schema`             | `DatasetSchema` of `ColumnSchema` entries              |
| `source`             | `SourceInfo` provenance                                |
| `datetime_columns`   | Detected datetime column names                         |
| `inferred_frequency` | pandas offset alias, if inferable                      |
| `target_column`      | Echoed when supplied (and validated)                   |
| `row_count` / `column_count` | Convenience accessors                          |

## Features

- **Automatic datatype detection** — logical types (`integer/float/boolean/datetime/categorical/string`) per column.
- **Datetime column detection** — datetime dtypes, name hints, and sampled parsing (≥90% success), or explicit hints.
- **Frequency inference** — `pandas.infer_freq` on the primary datetime column.
- **Duplicate column detection** — reported in metadata; policy `warn` (default) / `error` / `ignore`.
- **Basic schema validation** — non-empty frame, no unnamed columns.
- **File size validation** — optional `max_file_size_mb` ceiling.
- **Encoding detection** — `charset-normalizer` → `chardet` → UTF-8 (CSV).
- **Optional target-column validation** — presence check when a target is given.

## Design

```
IngestionService  (facade, BaseService)
      │ uses
LoaderFactory  ──selects──▶  IDataLoader
                                 ├── FileDataLoader ── CSVLoader / ExcelLoader / ParquetLoader
                                 └── SqlDataLoader  ── SQLiteLoader / SQLAlchemyLoader
```

- **Ports:** loaders satisfy the module's `IDataLoader` and the domain
  `IDataReader`. Selection is by `supports(request)`, so adding a source =
  writing a loader and registering it (`LoaderFactory.register`) — **no existing
  code changes** (Open/Closed).
- **Template method:** `BaseDataLoader.load()` runs
  *validate → read → inspect → assemble*; subclasses fill only the source-specific
  read and provenance steps (SRP).
- **Exceptions:** module-local subclasses of the centralized hierarchy
  (`UnsupportedSourceError`, `FileSizeExceededError`, `EmptyDatasetError`,
  `MissingTargetColumnError`, …) — catchable broadly as `DataError`.
- **Clean boundaries:** the pandas payload stays in the data layer; the domain
  `Dataset` entity remains pandas-free (`to_domain_dataset()` bridges).

## Explicitly NOT done here

No missing-value handling, outlier detection, feature engineering, scaling,
encoding of values, EDA, forecasting, model training, or dbt transformations.
Ingestion loads and describes data — nothing more.

## Tests

`tests/unit/test_data_ingestion.py` (run with plugin autoload disabled to avoid
an unrelated broken local plugin):

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/unit/test_data_ingestion.py -q
```
