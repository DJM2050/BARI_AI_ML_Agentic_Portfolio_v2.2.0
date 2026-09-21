import pytest
from ai_native_portfolio.synthetic_privacy import *

def test_synthetic_privacy_and_redaction():
    real=[1,2,3,4,5,6,7,8,9,10]
    syn=synthesize_numeric(real,20,seed=2); assert len(syn)==20
    text=redact_pii('email a@b.com phone +251 911 111 111'); assert '[EMAIL]' in text and '[PHONE]' in text
    rep=privacy_report(real,syn,['safe text'],max_exact_match_rate=1); assert rep.pii_hits==0
    bad=privacy_report(real,[1,2],['a@b.com'],max_exact_match_rate=1); assert not bad.pass_gate
    with pytest.raises(ValueError): synthesize_numeric([],2)


def test_report_dict_and_empty_synthetic():
    assert PrivacyReport(0,0,0,True).to_dict()['pass_gate']
    with pytest.raises(ValueError): privacy_report([1],[])
