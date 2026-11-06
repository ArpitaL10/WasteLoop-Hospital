import pytest

from services.scorecard_service import (
    LAYER_TESTS,
    PASSIONIT_DIMENSIONS,
    PRUTL_DIMENSIONS,
    ScorecardInputError,
    calculate_scorecard,
)


def playbook_inputs():
    scores = {
        "T01": 3.0, "T02": 2.5, "T03": 4.0, "T04": 2.0, "T05": 3.5,
        "T06": 2.0, "T07": 3.5, "T08": 3.0, "T09": 4.0,
        "T10": 2.5, "T11": 5.0, "T12": 4.5, "T13": 3.0,
        "T14": 3.0, "T15": 2.0, "T16": 2.5,
        "T17": 3.5, "T18": 2.0,
    }
    passionit = dict(zip(PASSIONIT_DIMENSIONS, [8.5, 7.0, 4.0, 6.5, 5.0, 6.0, 4.5, 3.0, 7.5]))
    prutl = dict(zip(PRUTL_DIMENSIONS, [8.0, 8.5, 9.0, 7.5, 8.0]))
    return scores, passionit, prutl


def calculate():
    scores, passionit, prutl = playbook_inputs()
    return calculate_scorecard(
        test_scores=scores,
        confidence=0.5,
        passionit_dimensions=passionit,
        prutl_dimensions=prutl,
        layer_weights={"L1": 0.15, "L2": 0.25, "L3": 0.35, "L4": 0.25},
        phi_thresholds={
            "strong_threshold": 6.0,
            "formula_threshold": 2.0,
            "formula_base": 0.1,
            "formula_slope": 0.15,
            "critical_multiplier": 0.01,
        },
        critical_tests=["T14", "T15", "T16"],
    )


def test_playbook_formula_outputs_are_computed_from_inputs():
    result = calculate()

    assert result["layer_scores"]["L1"] == pytest.approx(1.5)
    assert result["layer_scores"]["L2"] == pytest.approx(1.71875)
    assert result["layer_scores"]["L3"] == pytest.approx(1.25)
    assert result["layer_scores"]["L4"] == pytest.approx(1.375)
    assert result["bsi"] == pytest.approx(1.4359375)
    assert result["phi_components"] == {
        "T14": pytest.approx(0.55),
        "T15": pytest.approx(0.4),
        "T16": pytest.approx(0.475),
    }
    assert result["phi"] == pytest.approx(0.1045)
    assert result["sii"] == pytest.approx(0.15005546875)
    assert result["passionit"] == pytest.approx(5.7777777778)
    assert result["prutl"] == pytest.approx(8.2)
    assert result["capacity_survival"] == pytest.approx(0.18)
    assert result["usri"] == pytest.approx(
        result["passionit"] * result["capacity_survival"] * result["sii"]
    )


def test_adjusted_scores_keep_raw_inputs_separate():
    result = calculate()
    assert result["raw_test_scores"]["T01"] == 3.0
    assert result["adjusted_test_scores"]["T01"] == 1.5
    assert result["raw_test_scores"]["T14"] == 3.0


def test_missing_test_score_is_rejected():
    scores, passionit, prutl = playbook_inputs()
    del scores["T18"]
    with pytest.raises(ScorecardInputError, match="missing"):
        calculate_scorecard(
            scores, 0.5, passionit, prutl,
            {"L1": 0.15, "L2": 0.25, "L3": 0.35, "L4": 0.25},
            {"strong_threshold": 6, "formula_threshold": 2, "formula_base": 0.1,
             "formula_slope": 0.15, "critical_multiplier": 0.01},
            ["T14", "T15", "T16"],
        )


def test_out_of_range_or_non_finite_scores_are_rejected():
    scores, passionit, prutl = playbook_inputs()
    scores["T03"] = 10.1
    with pytest.raises(ScorecardInputError):
        calculate_scorecard(
            scores, 0.5, passionit, prutl,
            {"L1": 0.15, "L2": 0.25, "L3": 0.35, "L4": 0.25},
            {"strong_threshold": 6, "formula_threshold": 2, "formula_base": 0.1,
             "formula_slope": 0.15, "critical_multiplier": 0.01},
            ["T14", "T15", "T16"],
        )


def test_layer_weights_must_sum_to_one():
    scores, passionit, prutl = playbook_inputs()
    with pytest.raises(ScorecardInputError, match="sum to 1"):
        calculate_scorecard(
            scores, 0.5, passionit, prutl,
            {"L1": 0.2, "L2": 0.2, "L3": 0.3, "L4": 0.2},
            {"strong_threshold": 6, "formula_threshold": 2, "formula_base": 0.1,
             "formula_slope": 0.15, "critical_multiplier": 0.01},
            ["T14", "T15", "T16"],
        )
