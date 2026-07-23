# dbt models (auto-generated)

**Do not hand-edit.** These folders are populated at runtime by
`tsaistudio.dbt_layer.model_generator.SQLModelGenerator`, which converts the
user's preprocessing and feature-engineering choices into dbt SQL models.

Layering convention:

| Folder          | Materialization | Purpose                                            |
| --------------- | --------------- | -------------------------------------------------- |
| `staging/`      | view            | 1:1 typed/renamed views over raw ingested tables   |
| `intermediate/` | ephemeral       | Preprocessing steps (imputation, outlier handling) |
| `marts/`        | table           | Final clean feature dataset consumed by the ML layer |

The ML engine **always** consumes the `marts` output produced by dbt.
