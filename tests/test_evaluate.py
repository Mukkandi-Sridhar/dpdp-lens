import math

from dpdp_lens.evaluate import (bootstrap_ci, accuracy, cohen_kappa, evaluate, false_compliance_rate, macro_f1,
                                mcnemar, pairs)

HUMAN = {"a": {"N1": "present", "R4": "absent"}, "b": {"N1": "partial", "R4": "absent"}}
SYSTEM = {"a": {"N1": "present", "R4": "present"}, "b": {"N1": "partial", "R4": "absent"}}


def test_hand_computed_metrics():
    ps = pairs(HUMAN, SYSTEM)
    assert accuracy(ps) == 0.75
    assert false_compliance_rate(ps) == 0.5              # 1 of 2 absent items called present
    # expected agreement = (1*2 + 1*1 + 2*1) / 16 = 5/16
    assert math.isclose(cohen_kappa(ps), (0.75 - 5 / 16) / (1 - 5 / 16))
    assert math.isclose(macro_f1(ps), (2 / 3 + 1 + 2 / 3) / 3)


def test_unclear_is_not_false_compliance():
    assert false_compliance_rate(pairs({"a": {"R4": "absent"}}, {"a": {"R4": "unclear"}})) == 0


def test_missing_answers_are_reported():
    out = evaluate(HUMAN, {"a": SYSTEM["a"]})
    assert out["items"] == 2 and out["unanswered"] == 2


def test_mcnemar_exact():
    human = {"p": {str(i): "present" for i in range(10)}}
    good = {"p": {str(i): "present" for i in range(10)}}
    bad = {"p": {str(i): "present" if i < 4 else "absent" for i in range(10)}}
    r = mcnemar(human, good, bad)
    assert (r["only_a_right"], r["only_b_right"]) == (6, 0)
    assert math.isclose(r["p_value"], 2 / 64)
    assert mcnemar(human, good, good)["p_value"] == 1.0


def test_bootstrap_interval_contains_value_and_is_reproducible():
    ps = pairs(HUMAN, SYSTEM)
    lo, hi = bootstrap_ci(ps, accuracy, n=500)
    assert lo <= 0.75 <= hi and (lo, hi) == bootstrap_ci(ps, accuracy, n=500)
