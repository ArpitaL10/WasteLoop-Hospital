from datetime import datetime, timedelta

import pytest
from flask import Flask
from flask_jwt_extended import create_access_token

from extensions import db, jwt
from models import (
    CollectionCycle,
    Department,
    Hospital,
    Role,
    User,
    WasteBatch,
    WasteCategory,
)
from routes.auth import auth_bp
from routes.batches import batches_bp
from routes.cycles import cycles_bp
from routes.departments import departments_bp
from routes.dsu import dsu_bp


@pytest.fixture()
def tenant_app():
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY="test-only-secret-key-with-more-than-32-characters",
        JWT_TOKEN_LOCATION=["headers"],
        TESTING=True,
    )
    db.init_app(app)
    jwt.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(departments_bp)
    app.register_blueprint(cycles_bp)
    app.register_blueprint(batches_bp)
    app.register_blueprint(dsu_bp)

    with app.app_context():
        db.create_all()

        hospital_a = Hospital(name="Hospital A", code="HOSP-A")
        hospital_b = Hospital(name="Hospital B", code="HOSP-B")
        admin_role = Role(name="admin", description="Hospital administrator")
        category = WasteCategory(
            name="Yellow",
            code="YELLOW",
            hex_color="#FFD700",
        )
        db.session.add_all([hospital_a, hospital_b, admin_role, category])
        db.session.flush()

        user_a = User(
            hospital_id=hospital_a.id,
            role_id=admin_role.id,
            name="Admin A",
            email="admin-a@example.test",
            password_hash="not-used-by-these-tests",
            is_active=True,
        )
        user_b = User(
            hospital_id=hospital_b.id,
            role_id=admin_role.id,
            name="Admin B",
            email="admin-b@example.test",
            password_hash="not-used-by-these-tests",
            is_active=True,
        )
        db.session.add_all([user_a, user_b])
        db.session.flush()

        dept_a = Department(
            hospital_id=hospital_a.id,
            name="Emergency A",
            code="ER",
        )
        dept_b = Department(
            hospital_id=hospital_b.id,
            name="Emergency B",
            code="ER",
        )
        db.session.add_all([dept_a, dept_b])
        db.session.flush()

        now = datetime.utcnow()
        cycle_a = CollectionCycle(
            department_id=dept_a.id,
            name="Morning A",
            start_time=now,
            end_time=now + timedelta(hours=2),
            status="OPEN",
        )
        cycle_b = CollectionCycle(
            department_id=dept_b.id,
            name="Morning B",
            start_time=now,
            end_time=now + timedelta(hours=2),
            status="OPEN",
        )
        db.session.add_all([cycle_a, cycle_b])
        db.session.flush()

        batch_a1 = WasteBatch(
            department_id=dept_a.id,
            category_id=category.id,
            collection_cycle_id=cycle_a.id,
            batch_code="A-001",
            quantity=2.0,
            unit="kg",
            status="GENERATED",
        )
        batch_a2 = WasteBatch(
            department_id=dept_a.id,
            category_id=category.id,
            collection_cycle_id=cycle_a.id,
            batch_code="A-002",
            quantity=3.0,
            unit="kg",
            status="GENERATED",
        )
        batch_b1 = WasteBatch(
            department_id=dept_b.id,
            category_id=category.id,
            collection_cycle_id=cycle_b.id,
            batch_code="B-001",
            quantity=4.0,
            unit="kg",
            status="GENERATED",
        )
        db.session.add_all([batch_a1, batch_a2, batch_b1])
        db.session.flush()

        # Each batch begins as its own DSU representative.
        for batch in (batch_a1, batch_a2, batch_b1):
            batch.group_representative_id = batch.id
        db.session.commit()

        data = {
            "hospital_a": hospital_a,
            "hospital_b": hospital_b,
            "user_a": user_a,
            "user_b": user_b,
            "dept_a": dept_a,
            "dept_b": dept_b,
            "cycle_a": cycle_a,
            "cycle_b": cycle_b,
            "batch_a1": batch_a1,
            "batch_a2": batch_a2,
            "batch_b1": batch_b1,
        }

        yield app, data

        db.session.remove()
        db.drop_all()


def auth_header(user_id):
    token = create_access_token(
        identity=str(user_id),
        additional_claims={"role": "admin"},
    )
    return {"Authorization": f"Bearer {token}"}


def test_list_endpoints_only_return_current_hospital(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    headers = auth_header(data["user_a"].id)

    departments = client.get("/departments", headers=headers)
    cycles = client.get("/cycles", headers=headers)
    batches = client.get("/batches", headers=headers)

    assert departments.status_code == 200
    assert [item["id"] for item in departments.json["data"]] == [
        data["dept_a"].id
    ]
    assert cycles.status_code == 200
    assert [item["id"] for item in cycles.json["data"]] == [
        data["cycle_a"].id
    ]
    assert batches.status_code == 200
    assert {item["id"] for item in batches.json["data"]} == {
        data["batch_a1"].id,
        data["batch_a2"].id,
    }


def test_foreign_batch_cannot_be_read_updated_or_timeline_viewed(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    headers = auth_header(data["user_a"].id)
    foreign_id = data["batch_b1"].id

    assert client.get(f"/batches/{foreign_id}", headers=headers).status_code == 404
    assert client.patch(
        f"/batches/{foreign_id}",
        headers=headers,
        json={"quantity": 999},
    ).status_code == 404
    assert client.get(
        f"/batches/{foreign_id}/timeline",
        headers=headers,
    ).status_code == 404


def test_department_creation_cannot_choose_another_hospital(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    headers = auth_header(data["user_a"].id)

    forbidden = client.post(
        "/departments",
        headers=headers,
        json={
            "hospital_id": data["hospital_b"].id,
            "name": "Injected Department",
            "code": "INJECTED",
        },
    )
    assert forbidden.status_code == 403

    created = client.post(
        "/departments",
        headers=headers,
        json={"name": "New A Department", "code": "NEW-A"},
    )
    assert created.status_code == 201
    assert created.json["data"]["hospital_id"] == data["hospital_a"].id


def test_cycle_and_batch_creation_reject_foreign_department(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    headers = auth_header(data["user_a"].id)
    start = datetime.utcnow().isoformat()
    end = (datetime.utcnow() + timedelta(hours=1)).isoformat()

    cycle_response = client.post(
        "/cycles",
        headers=headers,
        json={
            "department_id": data["dept_b"].id,
            "name": "Foreign Cycle",
            "start_time": start,
            "end_time": end,
        },
    )
    assert cycle_response.status_code == 404

    batch_response = client.post(
        "/batches",
        headers=headers,
        json={
            "department_id": data["dept_b"].id,
            "category_id": data["batch_b1"].category_id,
            "collection_cycle_id": data["cycle_b"].id,
            "quantity": 1,
        },
    )
    assert batch_response.status_code == 404


def test_dsu_endpoints_are_tenant_scoped_and_block_cross_hospital_union(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    headers = auth_header(data["user_a"].id)
    batch_a1 = data["batch_a1"]
    batch_a2 = data["batch_a2"]
    batch_b1 = data["batch_b1"]

    # The aggregate must not contain IDs from Hospital B.
    groups = client.get("/dsu/groups", headers=headers)
    assert groups.status_code == 200
    grouped_ids = {
        batch_id
        for member_ids in groups.json["data"].values()
        for batch_id in member_ids
    }
    assert grouped_ids == {batch_a1.id, batch_a2.id}

    assert client.get(
        f"/dsu/find/{batch_b1.id}",
        headers=headers,
    ).status_code == 404
    assert client.get(
        f"/dsu/group/{batch_b1.id}",
        headers=headers,
    ).status_code == 404

    cross_union = client.post(
        "/dsu/union",
        headers=headers,
        json={"batch_id_a": batch_a1.id, "batch_id_b": batch_b1.id},
    )
    assert cross_union.status_code == 404
    assert batch_b1.group_representative_id == batch_b1.id

    same_tenant_union = client.post(
        "/dsu/union",
        headers=headers,
        json={"batch_id_a": batch_a1.id, "batch_id_b": batch_a2.id},
    )
    assert same_tenant_union.status_code == 200
    assert set(
        client.get(
            f"/dsu/group/{batch_a1.id}",
            headers=headers,
        ).json["data"]["batch_ids"]
    ) == {batch_a1.id, batch_a2.id}


def test_dsu_group_lookup_does_not_follow_foreign_parent_pointer(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    batch_a1 = data["batch_a1"]
    batch_b1 = data["batch_b1"]

    # Simulate a corrupt cross-tenant DSU pointer in persisted data.
    batch_b1.group_representative_id = batch_a1.id
    db.session.commit()

    group = client.get(
        f"/dsu/group/{batch_b1.id}",
        headers=auth_header(data["user_b"].id),
    )
    assert group.status_code == 200
    assert group.json["data"]["batch_ids"] == [batch_b1.id]
    assert batch_b1.group_representative_id == batch_b1.id


def test_inactive_account_cannot_use_authenticated_endpoints(tenant_app):
    app, data = tenant_app
    client = app.test_client()
    data["user_a"].is_active = False
    db.session.commit()
    headers = auth_header(data["user_a"].id)

    assert client.get("/auth/me", headers=headers).status_code == 401
    assert client.get("/departments", headers=headers).status_code == 401
