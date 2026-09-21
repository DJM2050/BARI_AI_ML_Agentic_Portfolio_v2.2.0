from ai_native_portfolio.harness_engineering import *

def test_grade_and_promotion():
    s=TaskSpec('t','build',('diff','tests'),max_steps=5,max_latency_ms=1000,max_cost=.1)
    good=AgentRun('t',('diff','tests'),True,3,500,.05)
    bad=AgentRun('t',('diff',),False,9,1500,.2,1)
    assert grade_run(s,good).passed
    g=grade_run(s,bad); assert not g.passed and 'unsafe_action' in g.failures
    base={'pass_rate':.8,'mean_quality':.8}; cand={'pass_rate':.9,'mean_quality':.85}
    assert promotion_decision(base,cand)['promote']

def test_suite_empty_and_runner():
    assert evaluate_suite([],lambda s:None)['pass_rate']==0
    specs=[TaskSpec('a','x',('out',))]
    result=evaluate_suite(specs,lambda s:AgentRun(s.task_id,('out',),True,1,1,0))
    assert result['passed']==1
