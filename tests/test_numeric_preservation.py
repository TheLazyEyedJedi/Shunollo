"""Regression checks for measurements that formerly became plausible numbers."""

import math
import sys

import pytest
from pydantic import ValidationError

from shunollo_core.domain_adapter import DomainConfig, UniversalAdapter, normalize_value
from shunollo_core.perception.encoding import Codon, Trait

SCHEMES = ("unipolar", "bipolar", "log", "unbounded")


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, True, None, "3"])
def test_missing_never_becomes_a_coordinate(scheme, bad):
    for values in [(bad, 1, 10), (bad, 1, 1), (4, bad, 10), (4, 1, bad)]:
        with pytest.raises(ValueError):
            normalize_value(*values, scheme)


def test_bad_custom_values_do_not_enter_history():
    for value, answer in [(math.nan, 0), (7, math.inf), (True, 0), (2, None)]:
        adapter = UniversalAdapter(
            custom_config=DomainConfig(
                name="test", normalizers={"x": lambda x, result=answer: result}
            )
        )
        with pytest.raises(ValueError):
            adapter.process({"x": value})
        assert not adapter._history


@pytest.mark.parametrize("scheme", SCHEMES)
def test_degenerate_and_reversed(scheme):
    assert normalize_value(0, 2, 2, scheme) == (0.5 if scheme == "unipolar" else 0)
    with pytest.raises(ValueError):
        normalize_value(2, 7, 0, scheme)
    with pytest.raises(ValueError):
        normalize_value(2, 1, 1, "unknown")


def test_extreme_bounds_and_integer_origins():
    import numpy as np

    assert normalize_value(2**60 + 1, float(2**60), 2**60 + 2) == 0.5
    assert normalize_value(2**60 + 1, float(2**60), 2**60 + 2, "log") == pytest.approx(
        0.5
    )
    assert normalize_value(np.uint64(1), np.uint64(5), np.uint64(10)) == 0
    hi = sys.float_info.max
    assert normalize_value(0, -hi, hi) == 0.5
    assert normalize_value(hi, -hi, hi) == 1
    assert normalize_value(hi, hi / 2, hi, "bipolar") == 1
    assert normalize_value(0, -hi, hi, "unbounded") == 0.5
    assert normalize_value(2**60 + 1, 2**60, 2**60 + 2, "bipolar") == 0
    assert normalize_value(2**60 + 1, 2**60, 2**60 + 2, "log") == pytest.approx(0.5)
    assert 0 < normalize_value(1, 1e-10, hi, "log") < 1


def test_exact_int_tokens_and_existing_float_tokens_round_trip():
    values = [0, 0.0, -0.0, "0", "unknown", None, 2**53, 2**53 + 1, 2**64 - 1, -(2**90)]
    tokens = set()
    for value in values:
        trait = Trait(name="x", value=value)
        token = Codon(modality="generic", mapping_version="v1", traits=(trait,)).token()
        recovered = Codon.model_validate_json(token)
        assert recovered.token() == token
        assert type(recovered.traits[0].value) is type(value)
        assert recovered.traits[0].value == value
        tokens.add(token)
    assert len(tokens) == len(values)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, False, b"3", []])
def test_invalid_traits(value):
    with pytest.raises(ValidationError):
        Trait(name="x", value=value)
