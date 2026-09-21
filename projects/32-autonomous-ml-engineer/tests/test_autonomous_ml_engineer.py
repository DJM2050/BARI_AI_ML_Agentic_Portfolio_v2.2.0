import pytest
from ai_native_portfolio.autonomous_ml_engineer import *

def test_model_search_selects_linear_for_linear_data():
    xs=list(range(12));ys=[2*x+1 for x in xs]
    r=run_model_search(xs,ys);assert r['selected']=='linear' and len(r['experiments'])==2
    lin=cross_validate(xs,ys,'linear');assert lin.mean_mae==0

def test_validation_and_unknown_model():
    with pytest.raises(ValueError):cross_validate([1],[1],'mean')
    with pytest.raises(ValueError):cross_validate([1,2,3],[1,2,3],'bad',2)
