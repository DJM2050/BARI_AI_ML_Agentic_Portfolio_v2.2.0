from __future__ import annotations
from dataclasses import dataclass, asdict
from math import log

@dataclass(frozen=True)
class TeacherSignal:
    example_id:str
    probabilities:dict[str,float]


def entropy(probabilities:dict[str,float])->float:
    return round(-sum(p*log(max(p,1e-12)) for p in probabilities.values() if p>0),6)


def distillation_loss(teacher:dict[str,float],student:dict[str,float])->float:
    keys=set(teacher)|set(student)
    return round(-sum(teacher.get(k,0.0)*log(max(student.get(k,0.0),1e-12)) for k in keys),6)


def select_informative(signals:list[TeacherSignal],top_k:int)->list[TeacherSignal]:
    return sorted(signals,key=lambda s:(-entropy(s.probabilities),s.example_id))[:top_k]


def route_by_confidence(student_probabilities:dict[str,float],threshold:float=.8)->dict:
    confidence=max(student_probabilities.values(),default=0.0)
    return {'route':'student' if confidence>=threshold else 'teacher','confidence':round(confidence,4)}


def compression_report(teacher_params_b:float,student_params_b:float,teacher_score:float,student_score:float)->dict:
    if teacher_params_b<=0 or student_params_b<=0: raise ValueError('parameter counts must be positive')
    return {'compression_ratio':round(teacher_params_b/student_params_b,2),'quality_retention':round(student_score/max(teacher_score,1e-12),4),'teacher_score':teacher_score,'student_score':student_score}
