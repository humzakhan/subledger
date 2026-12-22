import math

from subledger.backends.local_cpu.featurizer import feature_index, hashed_vector


def test_req_009_14_vectors_and_normalisation() -> None:
    """REQ-009-14: the section 1.4 vectors, unit norm for text and the zero vector for none."""
    assert feature_index("coffee", 16) == 38947
    assert feature_index("coffee shop", 16) == 56178
    assert feature_index("uber", 16) == 24835
    assert hashed_vector("Coffee!") == {38947: 1.0}
    assert 56178 in hashed_vector("coffee shop")
    vector = hashed_vector("coffee coffee shop #12")
    assert math.isclose(math.sqrt(sum(v * v for v in vector.values())), 1.0, abs_tol=1e-9)
    assert hashed_vector("") == {}
    assert hashed_vector("  -- ") == {}
