"""Composition root: wire foundation services into the DI container.

This is the *only* place that should know how to construct cross-cutting
services. It currently wires the foundation (configuration + logging) and leaves
clearly-marked TODO seams for services implemented in later milestones
(database, dbt, ML).
"""
from __future__ import annotations

from tsaistudio.infrastructure.config import AppConfig, get_settings
from tsaistudio.infrastructure.di.container import Container, get_container
from tsaistudio.infrastructure.logging import LoggerFactory, configure_logging


def bootstrap_container(container: Container | None = None) -> Container:
    """Register foundation services and return the populated container.

    Idempotent per container instance for the foundation bindings.

    Args:
        container: Container to populate; defaults to the global container.

    Returns:
        The populated :class:`Container`.
    """
    container = container or get_container()

    # --- Configuration (singleton instance) -------------------------------- #
    config: AppConfig = get_settings()
    container.register_instance(AppConfig, config)

    # --- Logging ----------------------------------------------------------- #
    configure_logging(config.logging)
    logger_factory = LoggerFactory(config.logging)
    container.register_instance(LoggerFactory, logger_factory)

    # --- Database ---------------------------------------------------------- #
    from tsaistudio.infrastructure.persistence import (
        DatabaseManager,
        SessionManager,
        UnitOfWork,
    )

    db_manager = DatabaseManager(config.database)
    db_manager.initialize()
    container.register_instance(DatabaseManager, db_manager)

    session_manager = SessionManager(db_manager.engine, expire_on_commit=False)
    container.register_instance(SessionManager, session_manager)

    container.register_factory(
        UnitOfWork, lambda: UnitOfWork(container.resolve(SessionManager))
    )

    # --- dbt transformation engine ----------------------------------------- #
    # TODO: bind ITransformationEngine -> concrete dbt-backed implementation:
    #   from tsaistudio.domain.interfaces import ITransformationEngine
    #   from tsaistudio.dbt_layer.pipeline.transformation_pipeline import TransformationPipeline
    #   container.register_singleton(ITransformationEngine, lambda: TransformationPipeline(config.dbt))

    # --- Machine learning services ----------------------------------------- #
    # TODO: bind ModelEngine, Evaluator, HyperparameterTuner, etc.

    return container
