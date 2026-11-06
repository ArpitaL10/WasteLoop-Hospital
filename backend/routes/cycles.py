from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import get_current_user, require_role
from extensions import db
from models import CollectionCycle, Department, WasteBatch


cycles_bp = Blueprint(
    "cycles",
    __name__,
    url_prefix="/cycles"
)


def _current_user_or_unauthorized():
    user = get_current_user()
    if user is None:
        return None, (jsonify({"error": "user_not_found_or_inactive"}), 401)
    return user, None


def _cycle_query_for_hospital(hospital_id):
    return CollectionCycle.query.join(
        Department,
        CollectionCycle.department_id == Department.id
    ).filter(Department.hospital_id == hospital_id)


@cycles_bp.route("", methods=["GET"])
@jwt_required()
def get_cycles():
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    cycles = _cycle_query_for_hospital(user.hospital_id).order_by(
        CollectionCycle.id
    ).all()

    return jsonify({
        "data": [
            {
                "id": cycle.id,
                "department_id": cycle.department_id,
                "name": cycle.name,
                "start_time": cycle.start_time.isoformat(),
                "end_time": cycle.end_time.isoformat(),
                "status": cycle.status,
            }
            for cycle in cycles
        ]
    }), 200


@cycles_bp.route("", methods=["POST"])
@require_role("admin")
def create_cycle():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    department_id = data.get("department_id")
    name = data.get("name")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    status = data.get("status", "OPEN")

    if department_id is None or not name or not start_time or not end_time:
        return jsonify({
            "error": "department_id, name, start_time and end_time are required"
        }), 400

    department = Department.query.filter_by(
        id=department_id,
        hospital_id=user.hospital_id
    ).first()

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    try:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
    except (TypeError, ValueError):
        return jsonify({
            "error": "invalid datetime format"
        }), 400

    if end < start:
        return jsonify({
            "error": "end_time must be greater than or equal to start_time"
        }), 400

    cycle = CollectionCycle(
        department_id=department.id,
        name=name,
        start_time=start,
        end_time=end,
        status=status,
    )

    db.session.add(cycle)
    db.session.commit()

    return jsonify({
        "data": {
            "id": cycle.id,
            "department_id": cycle.department_id,
            "name": cycle.name,
            "start_time": cycle.start_time.isoformat(),
            "end_time": cycle.end_time.isoformat(),
            "status": cycle.status,
        }
    }), 201


@cycles_bp.route("/<int:cycle_id>", methods=["GET"])
@jwt_required()
def get_cycle(cycle_id):
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    cycle = _cycle_query_for_hospital(user.hospital_id).filter(
        CollectionCycle.id == cycle_id
    ).first()

    if not cycle:
        return jsonify({
            "error": "cycle not found"
        }), 404

    batches = WasteBatch.query.join(
        Department,
        WasteBatch.department_id == Department.id
    ).filter(
        WasteBatch.collection_cycle_id == cycle.id,
        Department.hospital_id == user.hospital_id,
    ).order_by(WasteBatch.id).all()

    return jsonify({
        "data": {
            "id": cycle.id,
            "department_id": cycle.department_id,
            "name": cycle.name,
            "start_time": cycle.start_time.isoformat(),
            "end_time": cycle.end_time.isoformat(),
            "status": cycle.status,
            "batches": [
                {
                    "id": batch.id,
                    "batch_code": batch.batch_code,
                    "department_id": batch.department_id,
                    "category_id": batch.category_id,
                    "collection_cycle_id": batch.collection_cycle_id,
                    "quantity": batch.quantity,
                    "unit": batch.unit,
                    "status": batch.status,
                    "group_representative_id": batch.group_representative_id,
                    "generated_at": batch.generated_at.isoformat(),
                }
                for batch in batches
            ],
        }
    }), 200
