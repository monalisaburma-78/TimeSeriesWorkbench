# Foundation developer guide

The foundation is the reusable infrastructure every future module depends on. It
is **implemented and tested** (`tests/unit/test_foundation.py`). This guide shows
how to use each piece.

## 1. Configuration

```python
from tsaistudio.infrastructure.config import get_settings

config = get_settings()          # cached, process-wide AppConfig
config.database.url              # DatabaseConfig
config.logging.level             # LoggingConfig -> LogLevel
config.dbt.project_dir           # DbtConfig
config.ml.default_task           # MLConfig -> TaskType
config.environment.debug         # EnvironmentConfig
```

Precedence (low → high): built-in defaults → `configs/default.yaml` → `.env` →
`TSAISTUDIO_`-prefixed environment variables. Nested keys use `__`:

```
TSAISTUDIO_LOGGING__LEVEL=DEBUG
TSAISTUDIO_DATABASE__URL=sqlite:///custom.db
```

In tests, mutate the environment then call `reload_settings()`.

## 2. Logging

```python
from tsaistudio.infrastructure.logging import get_logger
log = get_logger(__name__)       # -> logger "tsaistudio.<module>"
log.info("message")
```

The composition root calls `configure_logging()` once (done by
`bootstrap_container`). Console + rotating file handlers are driven by
`LoggingConfig`; set `json_format=True` for structured logs.

## 3. Exceptions

All exceptions derive from `ApplicationError` and support messages, chaining and
structured context:

```python
from tsaistudio.infrastructure.exceptions import ModelError
raise ModelError("training failed", cause=err, model_id="xgb")
```

Catch broadly with `ApplicationError`, or narrowly (`DataError`, `DbtError`,
`ModelError`, `ExportError`, `VisualizationError`, …). `exc.to_dict()` yields a
log-friendly payload.

## 4. Dependency injection

```python
from tsaistudio.infrastructure.di import bootstrap_container
container = bootstrap_container()           # wires config + logging
config = container.resolve(AppConfig)
```

Register your own services in `infrastructure/di/bootstrap.py` (the only place
that should know concrete types):

```python
container.register_singleton(IMyService, lambda: MyService(...))
container.register_factory(IThing, lambda: Thing())   # transient
```

## 5. Base classes (`tsaistudio.common`)

Inherit these template bases (they add a logger + lifecycle to the domain ports):

| Base            | Extends port      | Implement                    |
| --------------- | ----------------- | ---------------------------- |
| `BaseService`   | —                 | your use-case methods        |
| `BaseEngine`    | —                 | `_execute()` (template)      |
| `BaseRepository`| `IRepository[T]`  | `add/get/list/delete`        |
| `BaseValidator` | `IDataValidator`  | `validate`                   |
| `BaseExporter`  | `IExporter`       | `export`                     |
| `BaseVisualizer`| `IVisualizer`     | `render`                     |
| `BaseModel`     | `IModel`          | `fit/predict`                |
| `BasePlugin`    | (plugin metadata) | set `metadata`               |

## 6. Registry & factories

```python
from tsaistudio.common.registries import MODEL_REGISTRY

@MODEL_REGISTRY.register("my.model")
class MyModel(BaseModel): ...
```

Factories (`ModelFactory`, `ExporterFactory`, `VisualizerFactory`,
`EngineFactory`, `PluginFactory`) resolve identifiers against these registries.
They are **placeholders** today — `create()` raises `NotImplementedError` until
the corresponding modules are built.

## 7. Utilities

`tsaistudio.infrastructure.utils`: `PathUtils`, `FileUtils`, `TimeUtils`,
`ValidationUtils` — pure, dependency-light helpers. No preprocessing/data logic.

## Running the tests

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/unit -q
```

(The env var is only needed to sidestep an unrelated broken third-party pytest
plugin in some local Anaconda installs.)
