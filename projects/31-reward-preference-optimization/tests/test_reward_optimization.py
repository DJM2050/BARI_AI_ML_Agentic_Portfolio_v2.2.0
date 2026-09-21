import pytest
from ai_native_portfolio.reward_optimization import *

def test_reward_training_and_policy_selection():
    ex=[PreferenceExample((1,1),(0,0)),PreferenceExample((.8,1),(.2,0))]
    w=train_reward_model(ex,2,epochs=30);assert pairwise_accuracy(w,ex)==1
    sel=policy_select(w,[('safe',(1,1)),('weak',(0,0))]);assert sel['selected']=='safe'
    with pytest.raises(ValueError):policy_select(w,[])

def test_empty_accuracy():assert pairwise_accuracy([1],[])==0
