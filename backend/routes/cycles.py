from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import require_role
from extensions import db
from models import CollectionCycle, Department, WasteBatch


cycles_bp = Blueprint(
    "cycles",
    __name__,
    url_prefix="/cycles"
)


@cycles_bp.route("", methods=["GET"])
@jwt_required()
def get_cycles():
    cycles = CollectionCycle.query.order_by(CollectionCycle.id).all()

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
    data = request.get_json() or {}

    department_id = data.get("department_id")
    name = data.get("name")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    status = data.get("status", "OPEN")

    if not department_id or not name or not start_time or not end_time:
        return jsonify({
            "error": "department_id, name, start_time and end_time are required"
        }), 400

    department = db.session.get(Department, department_id)

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    try:
        from datetime import datetime

        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)

    except ValueError:
        return jsonify({
            "error": "invalid datetime format"
        }), 400

    if end < start:
        return jsonify({
            "error": "end_time must be greater than or equal to start_time"
        }), 400

    cycle = CollectionCycle(
        department_id=department_id,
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
    cycle = db.session.get(CollectionCycle, cycle_id)

    if not cycle:
        return jsonify({
            "error": "cycle not found"
        }), 404

    batches = WasteBatch.query.filter_by(
        collection_cycle_id=cycle.id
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