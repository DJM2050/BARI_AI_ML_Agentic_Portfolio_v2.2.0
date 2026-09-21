from ai_native_portfolio.research_agent_lab import *

def test_research_synthesis_and_repro():
    h=Hypothesis('agent evals improve deployment reliability')
    ev=[EvidenceItem('p1','agent evals improve reliability',1,True),EvidenceItem('p2','agent evals do not improve reliability',-1,True)]
    s=synthesize(h,ev); assert s['support']>0 and s['contradiction']>0 and len(s['evidence'])==2
    c=replication_checklist(True,True,False,True); assert not c['ready'] and c['missing']==['seed']
