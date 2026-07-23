# TimeSeriesAIStudio — Architecture

This document describes the layered, plugin-based architecture. It is the
authoritative reference for where new code belongs. **No business algorithms are
implemented yet** — this repository currently contains the scaffold only.

## 1. Layering (Clean Architecture)

Dependencies point **inward**. Inner layers never import outer layers.

```
┌─────────────────────────────────────────────────────────────┐
│ Presentation Layer            src/tsaistudio/presentation     │  Streamlit UI
├─────────────────────────────────────────────────────────────┤
│ Application Layer             src/tsaistudio/application       │  Use cases / orchestration
├─────────────────────────────────────────────────────────────┤
│ Business Logic (Domain)       src/tsaistudio/domain           │  Entities + Interfaces (ports)
├───────────────┬──────────────────────┬──────────────────────┤
│ Data Layer    │ dbt Transform Layer  │ Machine Learning Layer │
│ data/         │ dbt_layer/           │ ml/                    │
├─────────────────────────────────────────────────────────────┤
│ Infrastructure Layer          src/tsaistudio/infrastructure   │  Config, logging, DI, persistence
└─────────────────────────────────────────────────────────────┘
```

The **domain** layer defines interfaces (ports) in `domain/interfaces`. All
outer layers depend on those abstractions, satisfying the **Dependency
Inversion Principle**. The **Dependency Injection** container
(`infrastructure/di`) is the composition root that binds interfaces to concrete
implementations.

### Shared kernel (`common/`)

Cross-cutting foundation reused by every layer lives in `src/tsaistudio/common/`
(a DDD *Shared Kernel*): abstract base classes (`BaseService`, `BaseEngine`,
`BaseRepository`, `BaseValidator`, `BaseExporter`, `BaseVisualizer`,
`BaseModel`), the generic `Registry` and the process-wide named registries,
registry-backed object factories, and centralized non-enum constants. It depends
only on `domain` and `infrastructure` — never the reverse.

The foundation (config, logging, exceptions, DI, base classes, registry,
factories, enums, utilities) is **fully implemented**; the factories and
registrations are intentional placeholders until each capability module lands.
See `docs/architecture/FOUNDATION.md` for the developer guide.

## 2. Unified Data Pipeline

A single pipeline drives every task type:

```
Upload Dataset ─┐
                ├─▶ Load into local SQLite ─▶ dbt Transformation Pipeline ─▶ Clean Feature Dataset ─▶ ML Pipeline ─▶ Evaluation ─▶ Reports ─▶ Export
SQL Database ───┘
```

Key invariant: **the ML engine always consumes the transformed dataset produced
by dbt** (the `marts` output). File uploads are landed into SQLite first so the
same dbt path serves both file and SQL sources.

Stages are modeled by `domain.enums.PipelineStage` and executed via
`IPipelineStage` implementations (Chain of Responsibility) coordinated by
`application.orchestration.PipelineOrchestrator`.

## 3. dbt Integration Layer

The user never sees dbt. `dbt_layer/` hides it entirely:

| Component               | Module                                     | Responsibility                          |
| ----------------------- | ------------------------------------------ | --------------------------------------- |
| dbt Project Management   | `dbt_layer/project_manager`               | Scaffold & maintain the dbt project     |
| SQL Model Generator      | `dbt_layer/model_generator`               | Turn preprocessing choices into models  |
| SQL Template Engine      | `dbt_layer/template_engine`               | Render SQL from Jinja templates         |
| dbt Runner               | `dbt_layer/runner`                        | Execute `dbt run`                       |
| dbt Test Runner          | `dbt_layer/test_runner`                   | Execute `dbt test`                      |
| Documentation            | `dbt_layer/documentation`                 | Generate/serve dbt docs                 |
| Warehouse Adapter        | `dbt_layer/adapters`                      | Render profiles per warehouse           |
| Transformation Pipeline  | `dbt_layer/pipeline`                      | Orchestrate the full flow               |

It implements the domain port `ITransformationEngine`, so the application layer
depends only on the abstraction.

## 4. Plugin Architecture

Everything extensible is a plugin registered with `plugins.PluginRegistry`:

- Preprocessing (`IPreprocessor`)
- Feature Engineering (`IFeatureEngineer`)
- Models (`IModel`) — forecasting, regression, classification, anomaly detection
- Evaluation Metrics (`IEvaluationMetric`)
- Explainability (`IExplainer`)
- Visualization (`IVisualizer`)
- Reports (`IReportGenerator`)
- Exporters (`IExporter`)

A plugin = capability interface **+** `BasePlugin` (metadata). New algorithms are
added by writing a plugin and registering it; **no existing code changes**
(Open/Closed Principle). Third-party plugins are discovered via the
`tsaistudio.plugins` entry-point group.

Because every `IModel` declares `supported_tasks`, the generic `ModelEngine`
handles all four task families without task-specific branching.

## 5. Module Map

See the top-level `README.md` for the full folder tree and the one-line purpose
of each module.

## 6. Development Order (suggested)

1. `infrastructure` (config, logging, exceptions, DI) — mostly scaffolded.
2. `data/ingestion` readers + SQLite landing.
3. `dbt_layer` (template engine → model generator → runner → pipeline).
4. `preprocessing` + `feature_engineering` plugins (with optional `to_sql`).
5. `ml` engine + first model plugins per task type.
6. `evaluation`, `explainability`, `visualization`.
7. `reporting`, `export`.
8. `presentation` (Streamlit pages) last, wiring services via DI.
