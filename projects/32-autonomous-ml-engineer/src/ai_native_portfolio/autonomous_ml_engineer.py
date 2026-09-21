from __future__ import annotations
from dataclasses import dataclass, asdict
from statistics import mean

@dataclass(frozen=True)
class ExperimentResult:
    model:str
    fold_mae:tuple[float,...]
    mean_mae:float
    complexity:int
    objective:float
    def to_dict(self)->dict:return asdict(self)


def _fit_linear(xs:list[float],ys:list[float])->tuple[float,float]:
    mx,my=mean(xs),mean(ys);den=sum((x-mx)**2 for x in xs)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0
    return my-slope*mx,slope


def _predict(model:str,train_x:list[float],train_y:list[float],x:float)->float:
    if model=='mean':return mean(train_y)
    if model=='linear':
        a,b=_fit_linear(train_x,train_y);return a+b*x
    raise ValueError('unknown model')


def cross_validate(xs:list[float],ys:list[float],model:str,folds:int=3,complexity_penalty:float=.01)->ExperimentResult:
    if len(xs)!=len(ys) or len(xs)<folds or folds<2:raise ValueError('invalid data/folds')
    maes=[]
    for fold in range(folds):
        test_idx=[i for i in range(len(xs)) if i%folds==fold]
        train_idx=[i for i in range(len(xs)) if i%folds!=fold]
        tx=[xs[i] for i in train_idx];ty=[ys[i] for i in train_idx]
        errors=[abs(ys[i]-_predict(model,tx,ty,xs[i])) for i in test_idx]
        maes.append(mean(errors))
    complexity=1 if model=='mean' else 2
    mm=mean(maes);obj=mm+complexity_penalty*complexity
    return ExperimentResult(model,tuple(round(x,4) for x in maes),round(mm,4),complexity,round(obj,4))


def run_model_search(xs:list[float],ys:list[float],models:tuple[str,...]=('mean','linear'))->dict:
    results=[cross_validate(xs,ys,m) for m in models]
    best=min(results,key=lambda r:(r.objective,r.complexity,r.model))
    return {'selected':best.model,'experiments':[r.to_dict() for r in results],'selection_rule':'min_cv_mae_plus_complexity_penalty'}
