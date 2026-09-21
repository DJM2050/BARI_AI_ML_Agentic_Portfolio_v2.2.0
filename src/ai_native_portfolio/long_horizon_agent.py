from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Callable


@dataclass(frozen=True)
class PlanNode:
    node_id:str
    objective:str
    deps:tuple[str,...]=()
    max_retries:int=1


@dataclass
class NodeState:
    status:str='pending'
    attempts:int=0
    result:str|None=None


class LongHorizonOrchestrator:
    def __init__(self,nodes:list[PlanNode]) -> None:
        self.nodes={n.node_id:n for n in nodes}
        self.state={n.node_id:NodeState() for n in nodes}
        self.checkpoints:list[dict]={} if False else []

    def ready(self)->list[str]:
        return sorted(nid for nid,n in self.nodes.items() if self.state[nid].status=='pending' and all(self.state[d].status=='done' for d in n.deps))

    def run(self,executor:Callable[[PlanNode,int],str],step_budget:int=100)->dict:
        steps=0
        while steps < step_budget:
            ready=self.ready()
            if not ready: break
            for nid in ready:
                node=self.nodes[nid]; st=self.state[nid]; st.attempts+=1; steps+=1
                try:
                    st.result=executor(node,st.attempts); st.status='done'
                except Exception as exc:
                    if st.attempts > node.max_retries: st.status='failed'; st.result=str(exc)
                    else: st.status='pending'; st.result=str(exc)
                self.checkpoints.append(self.snapshot())
                if steps>=step_budget: break
        blocked=[nid for nid,n in self.nodes.items() if self.state[nid].status=='pending' and any(self.state[d].status=='failed' for d in n.deps)]
        for nid in blocked: self.state[nid].status='blocked'
        return self.snapshot()

    def snapshot(self)->dict:
        return {'state':{k:asdict(v) for k,v in self.state.items()},'done':sum(v.status=='done' for v in self.state.values()),'failed':sum(v.status=='failed' for v in self.state.values())}
