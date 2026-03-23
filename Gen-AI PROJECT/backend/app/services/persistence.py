import logging
import os
from datetime import datetime, timezone
import importlib
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, String, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/cloudtwin_xpp",
)
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
MLFLOW_EXPERIMENT = os.getenv("MLFLOW_EXPERIMENT_NAME", "CloudTwin-X++")

PAYLOAD_TYPE = JSONB if DATABASE_URL.startswith("postgresql") else JSON


class Base(DeclarativeBase):
    pass


class ScenarioRun(Base):
    __tablename__ = "scenario_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    mlflow_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    request_payload: Mapped[dict[str, Any]] = mapped_column(PAYLOAD_TYPE, nullable=False)
    result_payload: Mapped[dict[str, Any]] = mapped_column(PAYLOAD_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


engine = create_engine(DATABASE_URL, future=True, pool_pre_ping=True)


def init_persistence() -> None:
    Base.metadata.create_all(bind=engine)


def _track_mlflow(stage: str, provider: str, params: dict[str, Any], metrics: dict[str, float]) -> str | None:
    try:
        mlflow = importlib.import_module("mlflow")
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment(MLFLOW_EXPERIMENT)
        with mlflow.start_run(run_name=f"{stage}-{provider}") as run:
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            return run.info.run_id
    except Exception:
        logger.exception("MLflow tracking failed")
        return None


def log_run(
    stage: str,
    provider: str,
    request_payload: dict[str, Any],
    result_payload: dict[str, Any],
    mlflow_params: dict[str, Any],
    mlflow_metrics: dict[str, float],
) -> str:
    run_id = str(uuid4())
    mlflow_run_id = _track_mlflow(stage, provider, mlflow_params, mlflow_metrics)

    row = ScenarioRun(
        id=run_id,
        stage=stage,
        provider=provider,
        mlflow_run_id=mlflow_run_id,
        request_payload=request_payload,
        result_payload=result_payload,
        created_at=datetime.now(timezone.utc),
    )

    try:
        with Session(engine) as session:
            session.add(row)
            session.commit()
    except SQLAlchemyError:
        logger.exception("Failed to persist scenario run")

    return run_id
