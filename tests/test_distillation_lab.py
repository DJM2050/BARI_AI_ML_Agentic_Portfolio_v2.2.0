import pytest
from ai_native_portfolio.distillation_lab import *

def test_distillation_metrics_and_route():
    t={'a':.8,'b':.2};s={'a':.7,'b':.3}
    assert distillation_loss(t,s)>0 and entropy(t)>0
    sig=[TeacherSignal('easy',{'a':.99,'b':.01}),TeacherSignal('hard',{'a':.5,'b':.5})]
    assert select_informative(sig,1)[0].example_id=='hard'
    assert route_by_confidence({'a':.9,'b':.1})['route']=='student'
    assert route_by_confidence({'a':.6,'b':.4})['route']=='teacher'
    r=compression_report(70,7,.9,.86);assert r['compression_ratio']==10
    with pytest.raises(ValueError):compression_report(0,1,.9,.8)
