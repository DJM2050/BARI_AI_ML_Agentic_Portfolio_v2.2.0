from ai_native_portfolio.context_memory import ContextDoc, RepositoryMemory


def test_search_prefers_relevant_adr():
    m = RepositoryMemory()
    m.add(ContextDoc("1", "bounded retry two attempts circuit breaker", "adr"))
    m.add(ContextDoc("2", "frontend button typography", "note"))
    result = m.search("retry attempts")
    assert result[0][0].doc_id == "1"
