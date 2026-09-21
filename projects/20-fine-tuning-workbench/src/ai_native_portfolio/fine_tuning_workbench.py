from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib
import json
import re

_EMAIL = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")


@dataclass(frozen=True)
class TrainingExample:
    prompt: str
    response: str
    split: str = 'train'


@dataclass(frozen=True)
class PreferencePair:
    prompt: str
    chosen: str
    rejected: str


@dataclass(frozen=True)
class DatasetAudit:
    total: int
    duplicates: int
    train_eval_leakage: int
    pii_hits: int
    fingerprint: str

    def to_dict(self) -> dict:
        return asdict(self)


def audit_dataset(examples: list[TrainingExample]) -> DatasetAudit:
    pairs = [(e.prompt.strip(), e.response.strip()) for e in examples]
    duplicates = len(pairs) - len(set(pairs))
    train = {(e.prompt.strip(), e.response.strip()) for e in examples if e.split == 'train'}
    evaluation = {(e.prompt.strip(), e.response.strip()) for e in examples if e.split != 'train'}
    leakage = len(train & evaluation)
    pii_hits = sum(bool(_EMAIL.search(e.prompt) or _EMAIL.search(e.response)) for e in examples)
    payload = json.dumps(sorted((e.prompt, e.response, e.split) for e in examples), ensure_ascii=False).encode()
    return DatasetAudit(len(examples), duplicates, leakage, pii_hits, hashlib.sha256(payload).hexdigest()[:16])


def lora_config(rank: int = 16, alpha: int = 32, dropout: float = 0.05, target_modules: tuple[str,...] = ('q_proj','v_proj')) -> dict:
    if rank <= 0 or alpha <= 0 or not (0 <= dropout < 1):
        raise ValueError('invalid LoRA hyperparameters')
    return {'method':'LoRA','r':rank,'lora_alpha':alpha,'lora_dropout':dropout,'target_modules':list(target_modules)}


def validate_preferences(pairs: list[PreferencePair]) -> dict:
    invalid = [i for i,p in enumerate(pairs) if not p.prompt.strip() or p.chosen.strip() == p.rejected.strip()]
    return {'total':len(pairs),'valid':len(pairs)-len(invalid),'invalid_indices':invalid}


def promotion_decision(base_score: float, tuned_score: float, safety_score: float, *, min_gain: float = 0.02, min_safety: float = 0.95) -> dict:
    gain = round(tuned_score - base_score, 4)
    promote = gain >= min_gain and safety_score >= min_safety
    return {'promote':promote,'quality_gain':gain,'safety_score':safety_score,'reason':'meets_gate' if promote else 'gate_failed'}
