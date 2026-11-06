from datetime import datetime

import pytest
from flask import Flask
from flask_jwt_extended import create_access_token

from extensions import db, jwt
from models import (
    Hospital,
    Role,
    User,
    ScorecardConfig,
    ScorecardLayer,
    ScorecardTest,
    ScorecardRun,
)
from routes.scorecard import scorecard_bp
from services.scorecard_service import PASSIONIT_DIMENSIONS, PRUTL_DIMENSIONS


@pytest.fixture()
def scorecard_app():
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY="scorecard-test-secret-key-with-more-than-32-characters",
        JWT_TOKEN_LOCATION=["headers"],
        TESTING=True,
    )
    db.init_app(app)
    jwt.init_app(app)
    app.register_blueprint(scorecard_bp)

    with app.app_context():
        db.create_all()

        hospital_a = Hospital(name="Hospital A", code="SC-A")
        hospital_b = Hospital(name="Hospital B", code="SC-B")
        admin_role = Role(name="admin", description="Administrator")
        auditor_role = Role(name="auditor", description="Auditor")
        staff_role = Role(name="staff", description="Staff")
        db.session.add_all([hospital_a, hospital_b, admin_role, auditor_role, staff_role])
        db.session.flush()

        admin = User(
            hospital_id=hospital_a.id, role_id=admin_role.id,
            name="Admin A", email="sc-admin@example.test",
            password_hash="unused", is_active=True,
        )
        auditor = User(
            hospital_id=hospital_a.id, role_id=auditor_role.id,
            name="Auditor A", email="sc-auditor@example.test",
            password_hash="unused", is_active=True,
        )
        other_admin = User(
            hospital_id=hospital_b.id, role_id=admin_role.id,
            name="Admin B", email="sc-admin-b@example.test",
            password_hash="unused", is_active=True,
        )
        staff = User(
            hospital_id=hospital_a.id, role_id=staff_role.id,
            name="Staff A", email="sc-staff@example.test",
            password_hash="unused", is_active=True,
        )
        db.session.add_all([admin, auditor, other_admin, staff])
        db.session.flush()

        weights = {"L1": 0.15, "L2": 0.25, "L3": 0.35, "L4": 0.25}
        layer_ids = {}
        for number, layer in enumerate(("L1", "L2", "L3", "L4"), start=1):
            record = ScorecardLayer(
                layer_number=number,
                name=f"Layer {number}",
                description=f"Layer {number}",
                weight=weights[layer],
            )
            db.session.add(record)
            db.session.flush()
            layer_ids[layer] = record.id

        layer_test_counts = {"L1": 5, "L2": 8, "L3": 3, "L4": 2}
        code_index = 1
        for layer, count in layer_test_counts.items():
            for _ in range(count):
                db.session.add(ScorecardTest(
                    layer_id=layer_ids[layer],
                    test_code=f"T{code_index:02d}",
                    name=f"Test {code_index}",
                    dimension=f"Dimension {code_index}",
                    definition="Test definition",
                    corrective_action="Test corrective action",
                ))
                code_index += 1

        db.session.add(ScorecardConfig(
            confidence=0.5,
            critical_tests=["T14", "T15", "T16"],
            phi_thresholds={
                "strong_threshold": 6.0,
                "formula_threshold": 2.0,
                "formula_base": 0.1,
                "formula_slope": 0.15,
                "critical_multiplier": 0.01,
            },
            layer_weights=weights,
            is_active=True,
        ))
        db.session.commit()

        values = {
            "hospital_a": hospital_a, "hospital_b": hospital_b,
            "admin": admin, "auditor": auditor,
            "other_admin": other_admin, "staff": staff,
        }
        yield app, values
        db.session.remove()
        db.drop_all()


def headers_for(user):
    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role.name},
    )
    return {"Authorization": f"Bearer {token}"}


def assessment_payload():
    return {
        "assessment_label": "Q1 2027 audit",
        "test_scores": {
            "T01": 3.0, "T02": 2.5, "T03": 4.0, "T04": 2.0, "T05": 3.5,
            "T06": 2.0, "T07": 3.5, "T08": 3.0, "T09": 4.0,
            "T10": 2.5, "T11": 5.0, "T12": 4.5, "T13": 3.0,
            "T14": 3.0, "T15": 2.0, "T16": 2.5,
            "T17": 3.5, "T18": 2.0,
        },
        "passionit_dimensions": dict(zip(
            PASSIONIT_DIMENSIONS, [8.5, 7.0, 4.0, 6.5, 5.0, 6.0, 4.5, 3.0, 7.5]
        )),
        "prutl_dimensions": dict(zip(
            PRUTL_DIMENSIONS, [8.0, 8.5, 9.0, 7.5, 8.0]
        )),
        "evidence": {
            "T01": {"source": "auditor_only", "notes": "Auditor inspected current records."}
        },
    }


def test_auditor_can_create_run_and_retrieve_calculated_api_response(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    response = client.post(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
        json=assessment_payload(),
    )

    assert response.status_code == 201
    run_data = response.json["data"]
    assert run_data["hospital_id"] == data["hospital_a"].id
    assert run_data["assessed_by_user_id"] == data["auditor"].id
    assert run_data["bsi"] == pytest.approx(1.4359375)
    assert run_data["sii"] == pytest.approx(0.15005546875)
    assert run_data["passionit"] == pytest.approx(5.7777777778)
    assert run_data["prutl"] == pytest.approx(8.2)
    assert run_data["usri"] == pytest.approx(
        run_data["passionit"] * 0.18 * run_data["sii"]
    )
    assert len(run_data["test_results"]) == 18
    assert run_data["test_results"][0]["score"] == 3.0
    assert run_data["test_results"][0]["adjusted_score"] == 1.5

    run_id = run_data["id"]
    detail = client.get(
        f"/scorecard/runs/{run_id}",
        headers=headers_for(data["auditor"]),
    )
    assert detail.status_code == 200
    assert detail.json["data"]["id"] == run_id


def test_scorecard_runs_are_isolated_by_hospital(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    create = client.post(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
        json=assessment_payload(),
    )
    run_id = create.json["data"]["id"]

    other_create = client.post(
        "/scorecard/runs",
        headers=headers_for(data["other_admin"]),
        json=assessment_payload(),
    )
    assert other_create.status_code == 201
    other_run_id = other_create.json["data"]["id"]

    owner_list = client.get(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
    )
    foreign_list = client.get(
        "/scorecard/runs",
        headers=headers_for(data["other_admin"]),
    )
    foreign_detail = client.get(
        f"/scorecard/runs/{run_id}",
        headers=headers_for(data["other_admin"]),
    )

    assert owner_list.status_code == 200
    assert [item["id"] for item in owner_list.json["data"]] == [run_id]
    assert foreign_list.status_code == 200
    assert [item["id"] for item in foreign_list.json["data"]] == [other_run_id]
    assert foreign_detail.status_code == 404


def test_staff_cannot_create_scorecard_run(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    response = client.post(
        "/scorecard/runs",
        headers=headers_for(data["staff"]),
        json=assessment_payload(),
    )
    assert response.status_code == 403


def test_missing_or_invalid_scores_are_rejected_without_creating_run(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    payload = assessment_payload()
    del payload["test_scores"]["T18"]
    response = client.post(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
        json=payload,
    )
    assert response.status_code == 400
    assert ScorecardRun.query.count() == 0




def test_get_scorecard_config_returns_approved_shared_formula_settings(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    response = client.get(
        "/scorecard/config",
        headers=headers_for(data["auditor"]),
    )
    assert response.status_code == 200
    assert response.json["data"]["confidence"] == pytest.approx(0.5)
    assert response.json["data"]["layer_weights"] == {
        "L1": 0.15, "L2": 0.25, "L3": 0.35, "L4": 0.25
    }


def test_client_cannot_claim_system_assisted_evidence(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    payload = assessment_payload()
    payload["evidence"] = {
        "T01": {"source": "system_assisted", "notes": "Client-supplied claim"}
    }
    response = client.post(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
        json=payload,
    )
    assert response.status_code == 400
    assert "system_assisted evidence is disabled" in response.json["error"]
    assert ScorecardRun.query.count() == 0


def test_client_cannot_override_approved_confidence(scorecard_app):
    app, data = scorecard_app
    client = app.test_client()
    payload = assessment_payload()
    payload["confidence"] = 1.0
    response = client.post(
        "/scorecard/runs",
        headers=headers_for(data["auditor"]),
        json=payload,
    )
    assert response.status_code == 400
    assert "confidence is controlled by the approved scorecard configuration" in response.json["error"]
    assert ScorecardRun.query.count() == 0
