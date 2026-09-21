from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class ArtifactCheck:
    path: str
    exists: bool
    nonempty: bool


@dataclass(frozen=True)
class DeploymentReadiness:
    ready: bool
    artifacts: tuple[ArtifactCheck, ...]

    def to_dict(self) -> dict:
        return {"ready": self.ready, "artifacts": [asdict(x) for x in self.artifacts]}


REQUIRED_ARTIFACTS = (
    "docker/Dockerfile",
    "docker-compose.integration.yml",
    "infra/postgres/init.sql",
    "observability/otel-collector.yaml",
    "observability/prometheus.yml",
    "k8s/base/deployment.yaml",
    "k8s/base/service.yaml",
    "k8s/base/networkpolicy.yaml",
    "docs/PRODUCTION_INTEGRATIONS_V2_1.md",
    "docs/PRODUCTION_RUNBOOK.md",
)


def validate_deployment_artifacts(root: str | Path, artifacts: Iterable[str] = REQUIRED_ARTIFACTS) -> DeploymentReadiness:
    root = Path(root)
    checks = []
    for rel in artifacts:
        p = root / rel
        exists = p.exists()
        checks.append(ArtifactCheck(rel, exists, exists and p.is_file() and p.stat().st_size > 0))
    return DeploymentReadiness(all(c.exists and c.nonempty for c in checks), tuple(checks))
