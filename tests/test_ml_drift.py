import pytest
from ai_native_portfolio.ml_drift import *

def test_drift_and_skew():
    r=[1,2,3,4,5,6,7,8,9,10]
    stable=detect_numeric_drift(r,[1,2,3,4,5,6,7,8,9,10]); assert not stable.drifted
    shifted=detect_numeric_drift(r,[20,21,22,23,24,25,26,27,28,29]); assert shifted.drifted
    assert training_serving_skew({'a':1,'b':2},{'a':1,'b':3,'c':1})==['b','c']

def test_psi_validation():
    with pytest.raises(ValueError): population_stability_index([], [1])


def test_report_dict_and_invalid_bins():
    assert DriftReport(0.1,0.2,False).to_dict()["psi"]==0.1
    with pytest.raises(ValueError): population_stability_index([1],[1],0)
