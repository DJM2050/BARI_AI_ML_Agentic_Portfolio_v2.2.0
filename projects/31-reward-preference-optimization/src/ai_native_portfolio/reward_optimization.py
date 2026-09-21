from __future__ import annotations
from dataclasses import dataclass
from math import exp

@dataclass(frozen=True)
class PreferenceExample:
    chosen:tuple[float,...]
    rejected:tuple[float,...]


def score(weights:list[float],features:tuple[float,...])->float:
    return sum(w*x for w,x in zip(weights,features))


def train_reward_model(examples:list[PreferenceExample],dims:int,epochs:int=50,lr:float=.1)->list[float]:
    weights=[0.0]*dims
    for _ in range(epochs):
        for e in examples:
            diff=[a-b for a,b in zip(e.chosen,e.rejected)]
            margin=sum(w*d for w,d in zip(weights,diff))
            prob=1/(1+exp(-max(-30,min(30,margin))))
            grad=1-prob
            for i,d in enumerate(diff[:dims]): weights[i]+=lr*grad*d
    return [round(w,6) for w in weights]


def pairwise_accuracy(weights:list[float],examples:list[PreferenceExample])->float:
    if not examples:return 0.0
    return round(sum(score(weights,e.chosen)>score(weights,e.rejected) for e in examples)/len(examples),4)


def policy_select(weights:list[float],candidates:list[tuple[str,tuple[float,...]]])->dict:
    if not candidates: raise ValueError('candidates required')
    ranked=sorted(((score(weights,f),name) for name,f in candidates),reverse=True)
    return {'selected':ranked[0][1],'scores':{name:round(s,4) for s,name in ranked}}
