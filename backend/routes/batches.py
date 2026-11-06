from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import get_current_user, require_role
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


def _current_user_or_unauthorized():
    user = get_current_user()
    if user is None:
        return None, (jsonify({"error": "user_not_found_or_inactive"}), 401)
    return user, None


def _batch_query_for_hospital(hospital_id):
    return WasteBatch.query.join(
        Department,
        WasteBatch.department_id == Department.id
    ).filter(Department.hospital_id == hospital_id)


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
    user = get_current_user()
    data = request.get_json(silent=True) or {}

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

    department = Department.query.filter_by(
        id=department_id,
        hospital_id=user.hospital_id
    ).first()

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    category = db.session.get(WasteCategory, category_id)

    if not category:
        return jsonify({
            "error": "category not found"
        }), 404

    cycle = CollectionCycle.query.filter_by(
        id=collection_cycle_id,
        department_id=department.id
    ).first()

    if not cycle:
        return jsonify({
            "error": "collection cycle not found for this department"
        }), 404

    batch_code = data.get("batch_code")
    if not batch_code:
        batch_code = f"WB-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"

    existing = WasteBatch.query.filter_by(batch_code=batch_code).first()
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

    batch.group_representative_id = batch.id
    maybe_union(batch, hospital_id=user.hospital_id)

    db.session.commit()

    return jsonify({
        "data": batch_to_dict(batch)
    }), 201


@batches_bp.route("", methods=["GET"])
@jwt_required()
def get_batches():
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    query = _batch_query_for_hospital(user.hospital_id)

    department_id = request.args.get("dept_id", type=int)
    category_id = request.args.get("category_id", type=int)
    cycle_id = request.args.get("cycle_id", type=int)
    status = request.args.get("status")

    if department_id is not None:
        query = query.filter(WasteBatch.department_id == department_id)

    if category_id is not None:
        query = query.filter(WasteBatch.category_id == category_id)

    if cycle_id is not None:
        query = query.filter(WasteBatch.collection_cycle_id == cycle_id)

    if status:
        query = query.filter(WasteBatch.status == status)

    batches = query.order_by(WasteBatch.id).all()

    return jsonify({
        "data": [batch_to_dict(batch) for batch in batches]
    }), 200


@batches_bp.route("/<int:batch_id>", methods=["GET"])
@jwt_required()
def get_batch(batch_id):
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    batch = _batch_query_for_hospital(user.hospital_id).filter(
        WasteBatch.id == batch_id
    ).first()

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
    user = get_current_user()
    batch = _batch_query_for_hospital(user.hospital_id).filter(
        WasteBatch.id == batch_id
    ).first()

    if not batch:
        return jsonify({
            "error": "batch not found"
        }), 404

    data = request.get_json(silent=True) or {}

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
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    batch = _batch_query_for_hospital(user.hospital_id).filter(
        WasteBatch.id == batch_id
    ).first()

    if not batch:
        return jsonify({
            "error": "batch not found"
        }), 404

    events = []

    for event in ClassificationEvent.query.filter_by(batch_id=batch_id).all():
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

    for event in TrackingEvent.query.filter_by(batch_id=batch_id).all():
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

    for record in TreatmentRecord.query.filter_by(batch_id=batch_id).all():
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
