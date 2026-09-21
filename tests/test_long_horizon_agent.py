from ai_native_portfolio.long_horizon_agent import *

def test_retry_checkpoint_and_dependencies():
    nodes=[PlanNode('a','first',(),1),PlanNode('b','second',('a',),0)]
    o=LongHorizonOrchestrator(nodes)
    def ex(n,attempt):
        if n.node_id=='a' and attempt==1: raise RuntimeError('transient')
        return 'ok'
    r=o.run(ex); assert r['done']==2 and len(o.checkpoints)>=3

def test_failure_blocks_dependent():
    o=LongHorizonOrchestrator([PlanNode('a','x',(),0),PlanNode('b','y',('a',),0)])
    r=o.run(lambda n,a: (_ for _ in ()).throw(RuntimeError('fail')))
    assert r['failed']==1 and r['state']['b']['status']=='blocked'
