import pytest
from ai_native_portfolio.time_series_ml import *

def test_trend_forecast_anomaly_backtest():
    v=[1,2,3,4,5,6]
    m=fit_trend(v); assert round(m.slope,3)==1
    assert forecast(v,2)==[7.0,8.0]
    assert len(anomaly_scores([1,2,3,20,5,6]))==6
    assert backtest(v,4)['mae']==0
    with pytest.raises(ValueError): fit_trend([1])
