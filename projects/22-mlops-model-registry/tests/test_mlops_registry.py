import pytest
from ai_native_portfolio.mlops_registry import *

def test_registry_lineage_and_promotion():
    r1=ExperimentRun('1','d1','c1',{'lr':.1},{'accuracy':.9,'safety':.99})
    r2=ExperimentRun('2','d2','c2',{'lr':.05},{'accuracy':.95,'safety':.99})
    reg=ModelRegistry(); reg.register(ModelVersion('m','1',r1)); reg.register(ModelVersion('m','2',r2))
    assert not reg.promote('m','1',{'accuracy':.92})['promoted']
    assert reg.promote('m','2',{'accuracy':.92,'safety':.98})['promoted']
    assert reg.models[('m','2')].stage=='production' and len(r1.lineage_signature)==16
    with pytest.raises(ValueError): reg.register(ModelVersion('m','1',r1))


def test_archive_previous_and_inventory():
    reg=ModelRegistry(); r1=ExperimentRun('1','d','c',{}, {'accuracy':1}); r2=ExperimentRun('2','d2','c2',{}, {'accuracy':1})
    reg.register(ModelVersion('m','1',r1)); reg.register(ModelVersion('m','2',r2))
    assert reg.promote('m','1',{'accuracy':.5})['promoted']
    assert reg.promote('m','2',{'accuracy':.5})['promoted']
    assert reg.models[('m','1')].stage=='archived' and len(reg.inventory())==2
