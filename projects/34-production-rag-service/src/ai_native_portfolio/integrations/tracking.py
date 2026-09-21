from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
import json
import time


@dataclass(frozen=True)
class TrackedRun:
    run_id: str
    experiment: str
    params: dict[str, Any]
    metrics: dict[str, float]
    tags: dict[str, str]
    created_at: float


class JsonExperimentTracker:
    """Portable local tracker used in tests and offline development."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log_run(self, run: TrackedRun) -> None:
        rows = []
        if self.path.exists():
            rows = json.loads(self.path.read_text(encoding="utf-8"))
        rows.append(asdict(run))
        self.path.write_text(json.dumps(rows, indent=2, sort_keys=True), encoding="utf-8")

    def runs(self) -> list[dict[str, Any]]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    @staticmethod
    def new_run(run_id: str, experiment: str, *, params: dict[str, Any], metrics: dict[str, float], tags: dict[str, str] | None = None) -> TrackedRun:
        return TrackedRun(run_id, experiment, params, metrics, tags or {}, time.time())


class MLflowExperimentTracker:
    def __init__(self, tracking_uri: str, experiment: str) -> None:
        try:
            import mlflow
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'mlops' optional dependencies to use MLflow") from exc
        self.mlflow = mlflow
        self.mlflow.set_tracking_uri(tracking_uri)
        self.mlflow.set_experiment(experiment)

    def log(self, *, params: dict[str, Any], metrics: dict[str, float], tags: dict[str, str] | None = None, artifacts: list[str] | None = None) -> str:
        with self.mlflow.start_run() as run:
            self.mlflow.log_params(params)
            self.mlflow.log_metrics(metrics)
            if tags:
                self.mlflow.set_tags(tags)
            for path in artifacts or []:
                self.mlflow.log_artifact(path)
            return str(run.info.run_id)

    def register_model(self, model_uri: str, name: str):
        return self.mlflow.register_model(model_uri, name)
