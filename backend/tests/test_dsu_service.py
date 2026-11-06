from datetime import datetime, timedelta

import pytest
from flask import Flask

from extensions import db
from models import CollectionCycle, Department, Hospital, WasteBatch, WasteCategory
from services.dsu_service import get_group


@pytest.fixture()
def app_context():
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        TESTING=True,
    )
    db.init_app(app)

    with app.app_context():
        db.create_all()
        hospital = Hospital(name="Test Hospital", code="TEST-H")
        db.session.add(hospital)
        db.session.flush()

        department = Department(
            hospital_id=hospital.id,
            name="Test Department",
            code="TEST-D",
        )
        category = WasteCategory(
            name="Yellow",
            code="YELLOW",
            hex_color="#FFD700",
        )
        db.session.add_all([department, category])
        db.session.flush()

        cycle = CollectionCycle(
            department_id=department.id,
            name="Test Cycle",
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow() + timedelta(hours=1),
            status="OPEN",
        )
        db.session.add(cycle)
        db.session.flush()

        batches = [
            WasteBatch(
                department_id=department.id,
                category_id=category.id,
                collection_cycle_id=cycle.id,
                batch_code=f"TEST-{index}",
                quantity=1.0,
                unit="kg",
                status="GENERATED",
            )
            for index in range(1, 4)
        ]
        db.session.add_all(batches)
        db.session.flush()

        # Simulate a valid DSU parent chain: 3 -> 2 -> 1.
        batches[0].group_representative_id = batches[0].id
        batches[1].group_representative_id = batches[0].id
        batches[2].group_representative_id = batches[1].id
        db.session.commit()

        yield app, [batch.id for batch in batches]

        db.session.remove()
        db.drop_all()


def test_get_group_includes_transitive_members(app_context):
    _app, batch_ids = app_context

    members = get_group(batch_ids[0])

    assert [batch.id for batch in members] == batch_ids


def test_get_group_can_start_from_indirect_member(app_context):
    _app, batch_ids = app_context

    members = get_group(batch_ids[2])

    assert {batch.id for batch in members} == set(batch_ids)


def test_get_group_returns_empty_for_unknown_batch(app_context):
    _app, _batch_ids = app_context

    assert get_group(99999) == []
