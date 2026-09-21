import pytest
from ai_native_portfolio.inference_optimizer import *

def test_plan_and_cache():
    bs=[Backend('cheap',.8,200,.001,8000,False,'int8'),Backend('private',.9,400,.004,16000,True,'fp16')]
    p=plan(bs,InferenceRequest(1000,200,.75,500,.01)); assert p.backend=='cheap' and p.batch_size==8
    p2=plan(bs,InferenceRequest(1000,200,.85,500,.01,True)); assert p2.backend=='private'
    assert cache_key('m','x')==cache_key('m','x')
    with pytest.raises(ValueError): plan(bs,InferenceRequest(9000,1,.99,10,.0001,True))


def test_execution_plan_dict_and_public_filtered_for_private():
    p=ExecutionPlan('x',.1,1,1,'int8'); assert p.to_dict()['backend']=='x'
    bs=[Backend('public',.9,100,.001,10000,False),Backend('private',.9,100,.002,10000,True,supports_batch=False)]
    chosen=plan(bs,InferenceRequest(3000,10,.8,200,.1,True)); assert chosen.backend=='private' and chosen.batch_size==1
