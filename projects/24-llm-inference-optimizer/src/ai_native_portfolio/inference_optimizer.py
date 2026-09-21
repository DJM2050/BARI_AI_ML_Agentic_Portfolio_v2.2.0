from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib


@dataclass(frozen=True)
class Backend:
    name:str
    quality:float
    latency_ms:int
    cost_per_1k_tokens:float
    max_context:int
    private:bool=False
    quantization:str='fp16'
    supports_batch:bool=True


@dataclass(frozen=True)
class InferenceRequest:
    input_tokens:int
    output_tokens:int
    min_quality:float
    max_latency_ms:int
    max_cost:float
    private_only:bool=False


@dataclass(frozen=True)
class ExecutionPlan:
    backend:str
    estimated_cost:float
    estimated_latency_ms:int
    batch_size:int
    quantization:str

    def to_dict(self)->dict:
        return asdict(self)


def plan(backends:list[Backend],req:InferenceRequest)->ExecutionPlan:
    total=req.input_tokens+req.output_tokens
    eligible=[]
    for b in backends:
        cost=total/1000*b.cost_per_1k_tokens
        if b.quality < req.min_quality or b.latency_ms > req.max_latency_ms or cost > req.max_cost or total > b.max_context:
            continue
        if req.private_only and not b.private:
            continue
        eligible.append((cost,b.latency_ms,b))
    if not eligible:
        raise ValueError('no backend satisfies constraints')
    cost,lat,b=min(eligible,key=lambda x:(x[0],x[1],-x[2].quality))
    batch=8 if b.supports_batch and req.input_tokens < 2048 else 1
    return ExecutionPlan(b.name,round(cost,6),lat,batch,b.quantization)


def cache_key(model:str,prompt:str,system:str='')->str:
    return hashlib.sha256(f'{model}\0{system}\0{prompt}'.encode()).hexdigest()[:24]
