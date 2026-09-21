from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib
import json


@dataclass(frozen=True)
class ExperimentRun:
    run_id: str
    dataset_hash: str
    code_sha: str
    params: dict[str, object]
    metrics: dict[str, float]

    @property
    def lineage_signature(self) -> str:
        payload = json.dumps({'dataset':self.dataset_hash,'code':self.code_sha,'params':self.params}, sort_keys=True, default=str).encode()
        return hashlib.sha256(payload).hexdigest()[:16]


@dataclass
class ModelVersion:
    name: str
    version: str
    run: ExperimentRun
    stage: str = 'candidate'


class ModelRegistry:
    def __init__(self) -> None:
        self.models: dict[tuple[str,str], ModelVersion] = {}

    def register(self, model: ModelVersion) -> None:
        key=(model.name, model.version)
        if key in self.models:
            raise ValueError('model version already registered')
        self.models[key]=model

    def promote(self, name: str, version: str, thresholds: dict[str,float]) -> dict:
        model=self.models[(name,version)]
        failed={k:(model.run.metrics.get(k),v) for k,v in thresholds.items() if model.run.metrics.get(k, float('-inf')) < v}
        if failed:
            return {'promoted':False,'failed':failed,'lineage':model.run.lineage_signature}
        for m in self.models.values():
            if m.name == name and m.stage == 'production':
                m.stage='archived'
        model.stage='production'
        return {'promoted':True,'failed':{},'lineage':model.run.lineage_signature}

    def inventory(self) -> list[dict]:
        return [dict(asdict(m), lineage=m.run.lineage_signature) for m in self.models.values()]
