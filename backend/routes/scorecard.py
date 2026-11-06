from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import get_current_user, require_role
from extensions import db
from models import (
    PassionitPrutlResult,
    ScorecardConfig,
    ScorecardLayer,
    ScorecardRun,
    ScorecardTest,
    ScorecardTestResult,
)
from services.scorecard_service import (
    LAYER_TESTS,
    PASSIONIT_DIMENSIONS,
    PRUTL_DIMENSIONS,
    ScorecardInputError,
    calculate_scorecard,
    get_active_scorecard_config,
    validate_score_map,
)


scorecard_bp = Blueprint("scorecard", __name__, url_prefix="/scorecard")


def _authenticated_user():
    user = get_current_user()
    if user is None:
        return None, (jsonify({"error": "user_not_found_or_inactive"}), 401)
    return user, None


def _config_payload(config):
    return {
        "confidence": config.confidence,
        "critical_tests": config.critical_tests,
        "phi_thresholds": config.phi_thresholds,
        "layer_weights": config.layer_weights,
        "is_active": config.is_active,
    }


def _run_payload(run, include_results=False):
    result = {
        "id": run.id,
        "hospital_id": run.hospital_id,
        "assessed_by_user_id": run.assessed_by_user_id,
        "assessment_label": run.assessment_label,
        "data_source": run.data_source,
        "status": run.status,
        "confidence": run.confidence,
        "bsi": run.bsi,
        "sii": run.sii,
        "passionit": run.passionit,
        "prutl": run.prutl,
        "usri": run.usri,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "calculation": run.calculation_snapshot,
    }

    if include_results:
        result["test_results"] = [
            {
                "test_code": item.test.test_code,
                "test_name": item.test.name,
                "layer": item.test.layer.layer_number,
                "score": item.score,
                "adjusted_score": item.adjusted_score,
                "evidence_source": item.evidence_source,
                "evidence_notes": item.evidence_notes,
            }
            for item in sorted(
                run.test_results,
                key=lambda row: row.test.test_code
            )
        ]
        macro = run.passionit_prutl_result
        result["passionit_prutl"] = (
            {
                "passionit_score": macro.passionit_score,
                "prutl_score": macro.prutl_score,
                "capacity_survival": macro.capacity_survival,
                "usri": macro.usri,
                "calculated_at": macro.calculated_at.isoformat(),
            }
            if macro else None
        )

    return result


@scorecard_bp.get("/tests")
@jwt_required()
def get_scorecard_tests():
    user, error = _authenticated_user()
    if error:
        return error

    layers = ScorecardLayer.query.order_by(ScorecardLayer.layer_number).all()
    payload = []
    for layer in layers:
        payload.append({
            "layer_number": layer.layer_number,
            "name": layer.name,
            "description": layer.description,
            "weight": layer.weight,
            "tests": [
                {
                    "test_code": test.test_code,
                    "name": test.name,
                    "dimension": test.dimension,
                    "definition": test.definition,
                    "corrective_action": test.corrective_action,
                }
                for test in sorted(layer.tests, key=lambda item: item.test_code)
            ],
        })
    return jsonify({"data": payload}), 200


@scorecard_bp.get("/config")
@jwt_required()
def get_scorecard_config():
    user, error = _authenticated_user()
    if error:
        return error

    config = get_active_scorecard_config()
    if config is None:
        return jsonify({"error": "scorecard_configuration_not_initialized"}), 503

    return jsonify({"data": _config_payload(config)}), 200


@scorecard_bp.patch("/config")
@require_role("admin")
def update_scorecard_config():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "request body must be a JSON object."}), 400
    allowed_fields = {"confidence", "layer_weights", "phi_thresholds"}
    unexpected_fields = sorted(set(data) - allowed_fields)
    if unexpected_fields:
        return jsonify({
            "error": "unsupported configuration fields",
            "fields": unexpected_fields,
        }), 400
    config = get_active_scorecard_config()
    if config is None:
        return jsonify({"error": "scorecard_configuration_not_initialized"}), 503

    try:
        next_confidence = config.confidence
        if "confidence" in data:
            next_confidence = float(data["confidence"])
            if not 0.0 <= next_confidence <= 1.0:
                raise ScorecardInputError("confidence must be between 0 and 1.")

        next_weights = config.layer_weights
        if "layer_weights" in data:
            next_weights = validate_score_map(
                data["layer_weights"], tuple(LAYER_TESTS), "layer_weights"
            )
            if abs(sum(next_weights.values()) - 1.0) > 1e-9:
                raise ScorecardInputError("layer_weights must sum to 1.")

        next_thresholds = config.phi_thresholds
        if "phi_thresholds" in data:
            values = data["phi_thresholds"]
            required = {
                "strong_threshold",
                "formula_threshold",
                "formula_base",
                "formula_slope",
                "critical_multiplier",
            }
            if not isinstance(values, dict) or set(values) != required:
                raise ScorecardInputError(
                    "phi_thresholds must contain exactly the five configured formula parameters."
                )
            next_thresholds = {
                key: float(value) for key, value in values.items()
            }
            from math import isfinite
            if any(not isfinite(value) for value in next_thresholds.values()):
                raise ScorecardInputError("phi_thresholds must contain finite numbers.")
            if not 0 <= next_thresholds["formula_threshold"] < next_thresholds["strong_threshold"] <= 10:
                raise ScorecardInputError(
                    "thresholds must satisfy 0 <= formula_threshold < strong_threshold <= 10."
                )
            if not 0 <= next_thresholds["formula_base"] <= 1:
                raise ScorecardInputError("formula_base must be between 0 and 1.")
            if not 0 <= next_thresholds["formula_slope"] <= 1:
                raise ScorecardInputError("formula_slope must be between 0 and 1.")
            if not 0 <= next_thresholds["critical_multiplier"] <= 1:
                raise ScorecardInputError("critical_multiplier must be between 0 and 1.")
    except (TypeError, ValueError, ScorecardInputError) as exc:
        return jsonify({"error": str(exc)}), 400

    # Preserve old configuration values as the source of previous runs.
    config.is_active = False
    updated = ScorecardConfig(
        confidence=next_confidence,
        critical_tests=config.critical_tests,
        phi_thresholds=next_thresholds,
        layer_weights=next_weights,
        is_active=True,
    )
    db.session.add(updated)
    db.session.commit()

    return jsonify({"data": _config_payload(updated)}), 200


@scorecard_bp.post("/runs")
@require_role("admin", "auditor")
def create_scorecard_run():
    user, error = _authenticated_user()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "request body must be a JSON object."}), 400
    config = get_active_scorecard_config()
    if config is None:
        return jsonify({"error": "scorecard_configuration_not_initialized"}), 503

    definitions = {
        item.test_code: item
        for item in ScorecardTest.query.all()
    }
    expected_codes = tuple(
        code for tests in LAYER_TESTS.values() for code in tests
    )
    missing_definitions = sorted(set(expected_codes) - set(definitions))
    if missing_definitions:
        return jsonify({
            "error": "scorecard_test_definitions_incomplete",
            "missing": missing_definitions,
        }), 503

    test_scores = data.get("test_scores")
    passionit_dimensions = data.get("passionit_dimensions")
    prutl_dimensions = data.get("prutl_dimensions")
    evidence = data.get("evidence", {})

    if not isinstance(evidence, dict):
        return jsonify({"error": "evidence must be an object."}), 400

    try:
        confidence = data.get("confidence", config.confidence)
        calculation = calculate_scorecard(
            test_scores=test_scores,
            confidence=confidence,
            passionit_dimensions=passionit_dimensions,
            prutl_dimensions=prutl_dimensions,
            layer_weights=config.layer_weights,
            phi_thresholds=config.phi_thresholds,
            critical_tests=config.critical_tests,
        )

        normalized_evidence = {}
        for code, item in evidence.items():
            if code not in expected_codes:
                raise ScorecardInputError(f"evidence contains unsupported test code: {code}.")
            if not isinstance(item, dict):
                raise ScorecardInputError(f"evidence.{code} must be an object.")
            source = item.get("source", "auditor_only")
            if source != "auditor_only":
                raise ScorecardInputError(
                    "system_assisted evidence is disabled until a verified server-side "
                    "evidence integration exists; submit auditor_only evidence."
                )
            notes = item.get("notes", "")
            if not isinstance(notes, str):
                raise ScorecardInputError(f"evidence.{code}.notes must be text.")
            normalized_evidence[code] = {"source": source, "notes": notes[:4000]}

        label = data.get("assessment_label")
        if label is not None and (
            not isinstance(label, str) or len(label.strip()) == 0 or len(label) > 150
        ):
            raise ScorecardInputError(
                "assessment_label must be non-empty text up to 150 characters."
            )
    except (TypeError, ValueError, ScorecardInputError) as exc:
        return jsonify({"error": str(exc)}), 400

    snapshot = {
        "formula_version": "SVT-18-playbook-as-written",
        "confidence": calculation["confidence"],
        "layer_scores": calculation["layer_scores"],
        "layer_weights": calculation["layer_weights"],
        "phi_components": calculation["phi_components"],
        "phi": calculation["phi"],
        "capacity_survival": calculation["capacity_survival"],
        "passionit_dimensions": calculation["passionit_dimensions"],
        "prutl_dimensions": calculation["prutl_dimensions"],
        "config": _config_payload(config),
    }

    try:
        run = ScorecardRun(
            hospital_id=user.hospital_id,
            assessed_by_user_id=user.id,
            assessment_label=(label.strip() if label else None),
            data_source="manual_assessment",
            status="COMPLETED",
            confidence=calculation["confidence"],
            bsi=calculation["bsi"],
            sii=calculation["sii"],
            passionit=calculation["passionit"],
            prutl=calculation["prutl"],
            usri=calculation["usri"],
            calculation_snapshot=snapshot,
        )
        db.session.add(run)
        db.session.flush()

        for code in expected_codes:
            detail = normalized_evidence.get(
                code, {"source": "auditor_only", "notes": ""}
            )
            db.session.add(ScorecardTestResult(
                run_id=run.id,
                test_id=definitions[code].id,
                evidence_source=detail["source"],
                score=calculation["raw_test_scores"][code],
                adjusted_score=calculation["adjusted_test_scores"][code],
                evidence_notes=detail["notes"] or None,
            ))

        db.session.add(PassionitPrutlResult(
            run_id=run.id,
            passionit_score=calculation["passionit"],
            prutl_score=calculation["prutl"],
            capacity_survival=calculation["capacity_survival"],
            usri=calculation["usri"],
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    db.session.refresh(run)
    return jsonify({"data": _run_payload(run, include_results=True)}), 201


@scorecard_bp.get("/runs")
@jwt_required()
def list_scorecard_runs():
    user, error = _authenticated_user()
    if error:
        return error

    runs = ScorecardRun.query.filter_by(
        hospital_id=user.hospital_id
    ).order_by(ScorecardRun.created_at.desc()).all()

    return jsonify({
        "data": [_run_payload(run) for run in runs]
    }), 200


@scorecard_bp.get("/runs/<int:run_id>")
@jwt_required()
def get_scorecard_run(run_id):
    user, error = _authenticated_user()
    if error:
        return error

    run = ScorecardRun.query.filter_by(
        id=run_id,
        hospital_id=user.hospital_id
    ).first()

    if run is None:
        return jsonify({"error": "scorecard_run_not_found"}), 404

    return jsonify({"data": _run_payload(run, include_results=True)}), 200
