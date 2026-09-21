from __future__ import annotations

from dataclasses import dataclass, asdict
from statistics import mean, pstdev


@dataclass(frozen=True)
class TrendModel:
    intercept:float
    slope:float

    def predict(self,t:float)->float:
        return self.intercept+self.slope*t


def fit_trend(values:list[float])->TrendModel:
    if len(values)<2: raise ValueError('at least two values required')
    xs=list(range(len(values))); mx=mean(xs); my=mean(values)
    denom=sum((x-mx)**2 for x in xs)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,values))/denom if denom else 0.0
    return TrendModel(my-slope*mx,slope)


def forecast(values:list[float],horizon:int)->list[float]:
    if horizon<0: raise ValueError('horizon must be non-negative')
    model=fit_trend(values)
    return [round(model.predict(i),4) for i in range(len(values),len(values)+horizon)]


def anomaly_scores(values:list[float])->list[float]:
    model=fit_trend(values)
    residuals=[v-model.predict(i) for i,v in enumerate(values)]
    sigma=pstdev(residuals) or 1.0
    return [round(abs(r)/sigma,4) for r in residuals]


def backtest(values:list[float],train_size:int)->dict:
    if train_size<2 or train_size>=len(values): raise ValueError('invalid train_size')
    preds=forecast(values[:train_size],len(values)-train_size)
    actual=values[train_size:]
    mae=mean(abs(a-p) for a,p in zip(actual,preds))
    return {'mae':round(mae,4),'predictions':preds,'actual':actual}
