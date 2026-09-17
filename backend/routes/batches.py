from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import require_role
from extensions import db
from models import (
    CollectionCycle,
    Department,
    WasteBatch,
    WasteCategory,
    ClassificationEvent,
    TrackingEvent,
    TreatmentRecord,
)
from services.dsu_service import maybe_union


batches_bp = Blueprint(
    "batches",
    __name__,
    url_prefix="/batches"
)


def batch_to_dict(batch):
    return {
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


@batches_bp.route("", methods=["POST"])
@require_role("admin", "staff", "handler")
def create_batch():
    data = request.get_json() or {}

    department_id = data.get("department_id")
    category_id = data.get("category_id")
    collection_cycle_id = data.get("collection_cycle_id")
    quantity = data.get("quantity")
    unit = data.get("unit", "kg")
    status = data.get("status", "GENERATED")

    if (
        department_id is None
        or category_id is None
        or collection_cycle_id is None
        or quantity is None
    ):
        return jsonify({
            "error": "department_id, category_id, collection_cycle_id and quantity are required"
        }), 400

    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        return jsonify({
            "error": "quantity must be a valid number"
        }), 400

    if quantity < 0:
        return jsonify({
            "error": "quantity must be greater than or equal to 0"
        }), 400

    department = db.session.get(Department, department_id)

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    category = db.session.get(WasteCategory, category_id)

    if not category:
        return jsonify({
            "error": "category not found"
        }), 404

    cycle = db.session.get(CollectionCycle, collection_cycle_id)

    if not cycle:
        return jsonify({
            "error": "collection cycle not found"
        }), 404

    if cycle.department_id != department.id:
        return jsonify({
            "error": "collection cycle does not belong to the selected department"
        }), 400

    batch_code = data.get("batch_code")

    if not batch_code:
        batch_code = f"WB-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"

    existing = WasteBatch.query.filter_by(
        batch_code=batch_code
    ).first()

    if existing:
        return jsonify({
            "error": "batch_code already exists"
        }), 409

    batch = WasteBatch(
        department_id=department.id,
        category_id=category.id,
        collection_cycle_id=cycle.id,
        batch_code=batch_code,
        quantity=quantity,
        unit=unit,
        status=status,
        generated_at=datetime.utcnow(),
    )

    db.session.add(batch)
    db.session.flush()

    # Every newly created batch starts as its own DSU representative.
    batch.group_representative_id = batch.id

    # Immediately perform the automatic DSU union check.
    maybe_union(batch)

    db.session.commit()

    return jsonify({
        "data": batch_to_dict(batch)
    }), 201


@batches_bp.route("", methods=["GET"])
@jwt_required()
def get_batches():
    query = WasteBatch.query

    department_id = request.args.get("dept_id", type=int)
    category_id = request.args.get("category_id", type=int)
    cycle_id = request.args.get("cycle_id", type=int)
    status = request.args.get("status")

    if department_id is not None:
        query = query.filter(
            WasteBatch.department_id == department_id
        )

    if category_id is not None:
        query = query.filter(
            WasteBatch.category_id == category_id
        )

    if cycle_id is not None:
        query = query.filter(
            WasteBatch.collection_cycle_id == cycle_id
        )

    if status:
        query = query.filter(
            WasteBatch.status == status
        )

    batches = query.order_by(WasteBatch.id).all()

    return jsonify({
        "data": [
            batch_to_dict(batch)
            for batch in batches
        ]
    }), 200


@batches_bp.route("/<int:batch_id>", methods=["GET"])
@jwt_required()
def get_batch(batch_id):
    batch = db.session.get(WasteBatch, batch_id)

    if not batch:
        return jsonify({
            "error": "batch not found"
        }), 404

    return jsonify({
        "data": batch_to_dict(batch)
    }), 200


@batches_bp.route("/<int:batch_id>", methods=["PATCH"])
@require_role("admin", "staff", "handler")
def update_batch(batch_id):
    batch = db.session.get(WasteBatch, batch_id)

    if not batch:
        return jsonify({
            "error": "batch not found"
        }), 404

    data = request.get_json() or {}

    if "quantity" in data:
        try:
            quantity = float(data["quantity"])
        except (TypeError, ValueError):
            return jsonify({
                "error": "quantity must be a valid number"
            }), 400

        if quantity < 0:
            return jsonify({
                "error": "quantity must be greater than or equal to 0"
            }), 400

        batch.quantity = quantity

    if "unit" in data:
        batch.unit = data["unit"]

    if "status" in data:
        batch.status = data["status"]

    db.session.commit()

    return jsonify({
        "data": batch_to_dict(batch)
    }), 200


@batches_bp.route("/<int:batch_id>/timeline", methods=["GET"])
@jwt_required()
def get_batch_timeline(batch_id):
    batch = db.session.get(WasteBatch, batch_id)

    if not batch:
        return jsonify({
            "error": "batch not found"
        }), 404

    events = []

    for event in ClassificationEvent.query.filter_by(
        batch_id=batch_id
    ).all():
        timestamp = event.verified_at or event.created_at

        events.append({
            "type": "classification",
            "id": event.id,
            "timestamp": timestamp.isoformat(),
            "details": {
                "predicted_category": event.predicted_category,
                "predicted_subtype": event.predicted_subtype,
                "confidence": event.confidence,
                "verified_category": event.verified_category,
                "verified_subtype": event.verified_subtype,
            },
        })

    for event in TrackingEvent.query.filter_by(
        batch_id=batch_id
    ).all():
        events.append({
            "type": "tracking",
            "id": event.id,
            "timestamp": event.timestamp.isoformat(),
            "details": {
                "event_type": event.event_type,
                "location": event.location,
                "latitude": event.latitude,
                "longitude": event.longitude,
                "source": event.source,
            },
        })

    for record in TreatmentRecord.query.filter_by(
        batch_id=batch_id
    ).all():
        events.append({
            "type": "treatment",
            "id": record.id,
            "timestamp": record.treated_at.isoformat(),
            "details": {
                "treatment_method": record.treatment_method,
                "facility_name": record.facility_name,
                "quantity_processed": record.quantity_processed,
                "unit": record.unit,
                "status": record.status,
                "recovery_method": record.recovery_method,
                "recovery_quantity": record.recovery_quantity,
            },
        })

    events.sort(key=lambda event: event["timestamp"])

    return jsonify({
        "data": {
            "batch": batch_to_dict(batch),
            "timeline": events,
        }
    }), 200