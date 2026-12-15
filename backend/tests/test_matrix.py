from app.engine.matrix import expand_query_matrix


def test_expand_query_matrix_cross_product_and_dedupe():
    queries = expand_query_matrix(
        keywords=["dental clinic", "Dental Clinic", "orthodontist"],
        locations=["Austin TX", "Dallas TX"],
        modifiers=["best", "top"],
    )
    texts = [q.query for q in queries]
    assert len(texts) == len(set(t.lower() for t in texts))
    assert "best dental clinic Austin TX" in texts
    assert "top orthodontist Dallas TX" in texts
    assert len(queries) == 8


def test_expand_query_matrix_respects_max_queries():
    queries = expand_query_matrix(
        keywords=["plumber", "roofer", "electrician"],
        locations=["Austin", "Dallas", "Houston", "Miami"],
        modifiers=["top", "local"],
        max_queries=5,
    )
    assert len(queries) == 5
