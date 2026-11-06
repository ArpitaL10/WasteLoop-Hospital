from math import isclose, isfinite, prod

from models import ScorecardConfig


PASSIONIT_DIMENSIONS = (
    "purpose_driven_throughput",
    "autonomous_asset_depth",
    "systemic_skill_upskilling",
    "sovereign_tech_ingestion",
    "infrastructure_agility",
    "operational_longevity",
    "network_nodes_connectivity",
    "innovation_velocity",
    "trust_generation_capacity",
)

PRUTL_DIMENSIONS = (
    "predatory_profit_maximization",
    "regulatory_paperwork_spoofing",
    "un_empowered_labor_exploitation",
    "transactional_myopia",
    "legacy_infrastructure_inertia",
)

LAYER_TESTS = {
    "L1": ("T01", "T02", "T03", "T04", "T05"),
    "L2": ("T06", "T07", "T08", "T09", "T10", "T11", "T12", "T13"),
    "L3": ("T14", "T15", "T16"),
    "L4": ("T17", "T18"),
}


class ScorecardInputError(ValueError):
    pass


def _number(value, field, minimum=0.0, maximum=10.0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScorecardInputError(f"{field} must be a number.")
    numeric = float(value)
    if not isfinite(numeric) or not minimum <= numeric <= maximum:
        raise ScorecardInputError(
            f"{field} must be between {minimum:g} and {maximum:g}."
        )
    return numeric


def validate_score_map(values, expected_keys, field_name):
    if not isinstance(values, dict):
        raise ScorecardInputError(f"{field_name} must be an object.")

    missing = sorted(set(expected_keys) - set(values))
    unexpected = sorted(set(values) - set(expected_keys))
    if missing:
        raise ScorecardInputError(
            f"{field_name} is missing: {', '.join(missing)}."
        )
    if unexpected:
        raise ScorecardInputError(
            f"{field_name} contains unsupported keys: {', '.join(unexpected)}."
        )

    return {
        key: _number(values[key], f"{field_name}.{key}")
        for key in expected_keys
    }


def calculate_phi(raw_score, thresholds):
    """Apply the playbook's piecewise shock coefficient to a raw T14-T16 score."""
    score = _number(raw_score, "critical test score")
    strong_threshold = float(thresholds["strong_threshold"])
    formula_threshold = float(thresholds["formula_threshold"])
    formula_base = float(thresholds["formula_base"])
    formula_slope = float(thresholds["formula_slope"])
    critical_multiplier = float(thresholds["critical_multiplier"])

    if score >= strong_threshold:
        return 1.0
    if score >= formula_threshold:
        return formula_base + formula_slope * score
    return critical_multiplier


def calculate_scorecard(
    test_scores,
    confidence,
    passionit_dimensions,
    prutl_dimensions,
    layer_weights,
    phi_thresholds,
    critical_tests,
):
    """Calculate scorecard metrics using the formulas in the supplied SVT-18 playbook.

    Confidence-adjusted test scores are used for layer averages and BSI.
    The shock coefficient uses the raw scores for the configured critical tests,
    as shown in the playbook's calculation example.
    """
    codes = tuple(code for tests in LAYER_TESTS.values() for code in tests)
    raw_scores = validate_score_map(test_scores, codes, "test_scores")
    confidence = _number(confidence, "confidence", 0.0, 1.0)

    passionit_values = validate_score_map(
        passionit_dimensions, PASSIONIT_DIMENSIONS, "passionit_dimensions"
    )
    prutl_values = validate_score_map(
        prutl_dimensions, PRUTL_DIMENSIONS, "prutl_dimensions"
    )

    if not isinstance(layer_weights, dict):
        raise ScorecardInputError("Configured layer weights are invalid.")

    expected_layers = tuple(LAYER_TESTS)
    weights = validate_score_map(
        layer_weights, expected_layers, "layer_weights"
    )
    if not isclose(sum(weights.values()), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ScorecardInputError("Configured layer weights must sum to 1.")

    if not isinstance(critical_tests, list) or not critical_tests:
        raise ScorecardInputError("Configured critical tests are invalid.")
    if any(code not in raw_scores for code in critical_tests):
        raise ScorecardInputError("Configured critical tests must be T01-T18.")

    adjusted_scores = {
        code: score * confidence
        for code, score in raw_scores.items()
    }

    layer_scores = {
        layer: sum(adjusted_scores[code] for code in tests) / len(tests)
        for layer, tests in LAYER_TESTS.items()
    }

    bsi = sum(
        weights[layer] * layer_scores[layer]
        for layer in expected_layers
    )

    phi_components = {
        code: calculate_phi(raw_scores[code], phi_thresholds)
        for code in critical_tests
    }
    phi = prod(phi_components.values())
    sii = bsi * phi

    passionit = sum(passionit_values.values()) / len(passionit_values)
    prutl = sum(prutl_values.values()) / len(prutl_values)
    capacity_survival = (10.0 - prutl) / 10.0
    usri = passionit * capacity_survival * sii

    return {
        "confidence": confidence,
        "raw_test_scores": raw_scores,
        "adjusted_test_scores": adjusted_scores,
        "layer_scores": layer_scores,
        "layer_weights": weights,
        "bsi": bsi,
        "phi_components": phi_components,
        "phi": phi,
        "sii": sii,
        "passionit_dimensions": passionit_values,
        "passionit": passionit,
        "prutl_dimensions": prutl_values,
        "prutl": prutl,
        "capacity_survival": capacity_survival,
        "usri": usri,
    }


def get_active_scorecard_config():
    return ScorecardConfig.query.filter_by(is_active=True).order_by(
        ScorecardConfig.id.desc()
    ).first()
