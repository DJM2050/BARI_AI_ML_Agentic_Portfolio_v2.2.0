import pytest
from ai_native_portfolio.fine_tuning_workbench import *

def test_dataset_audit_and_lora():
    data=[TrainingExample('a','b','train'),TrainingExample('a','b','train'),TrainingExample('c','mail me x@y.com','eval')]
    a=audit_dataset(data); assert a.duplicates==1 and a.pii_hits==1 and len(a.fingerprint)==16
    assert lora_config(8,16)['r']==8
    with pytest.raises(ValueError): lora_config(0,1)

def test_preferences_and_promotion():
    pairs=[PreferencePair('q','good','bad'),PreferencePair('q2','same','same')]
    assert validate_preferences(pairs)['invalid_indices']==[1]
    assert promotion_decision(.7,.74,.98)['promote']
    assert not promotion_decision(.7,.71,.99)['promote']


def test_audit_dict_and_leakage():
    ex=[TrainingExample('same','answer','train'),TrainingExample('same','answer','eval')]
    a=audit_dataset(ex); assert a.train_eval_leakage==1 and a.to_dict()['total']==2
