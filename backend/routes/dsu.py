from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import get_current_user
from models import Department, WasteBatch
from services.dsu_service import (
    find_representative,
    union,
    get_group,
    get_all_groups,
)

dsu_bp = Blueprint("dsu", __name__)


def batch_ids(batches):
    return [batch.id for batch in batches]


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


@dsu_bp.get("/dsu/groups")
@jwt_required()
def groups():
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    return jsonify({
        "data": get_all_groups(hospital_id=user.hospital_id)
    }), 200


@dsu_bp.get("/dsu/find/<int:batch_id>")
@jwt_required()
def find(batch_id):
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    if not _batch_query_for_hospital(user.hospital_id).filter(
        WasteBatch.id == batch_id
    ).first():
        return jsonify({"error": "batch_not_found"}), 404

    representative = find_representative(
        batch_id,
        hospital_id=user.hospital_id
    )

    if representative is None:
        return jsonify({"error": "batch_not_found"}), 404

    return jsonify({
        "data": {
            "batch_id": batch_id,
            "representative_id": representative
        }
    }), 200


@dsu_bp.get("/dsu/group/<int:batch_id>")
@jwt_required()
def group(batch_id):
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    batches = get_group(batch_id, hospital_id=user.hospital_id)

    if not batches:
        return jsonify({
            "error": "batch_not_found"
        }), 404

    representative = find_representative(
        batch_id,
        hospital_id=user.hospital_id
    )

    return jsonify({
        "data": {
            "representative_id": representative,
            "batch_ids": batch_ids(batches)
        }
    }), 200


@dsu_bp.post("/dsu/union")
@jwt_required()
def manual_union():
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    batch_id_a = data.get("batch_id_a")
    batch_id_b = data.get("batch_id_b")

    if batch_id_a is None or batch_id_b is None:
        return jsonify({
            "error": "batch_id_a and batch_id_b are required"
        }), 400

    tenant_batches = _batch_query_for_hospital(user.hospital_id)
    batch_a = tenant_batches.filter(WasteBatch.id == batch_id_a).first()
    batch_b = tenant_batches.filter(WasteBatch.id == batch_id_b).first()

    if batch_a is None or batch_b is None:
        # Do not reveal whether an out-of-tenant batch exists.
        return jsonify({"error": "batch_not_found"}), 404

    representative = union(
        batch_id_a,
        batch_id_b,
        hospital_id=user.hospital_id
    )

    if representative is None:
        return jsonify({"error": "batch_not_found"}), 404

    return jsonify({
        "data": {
            "batch_id_a": batch_id_a,
            "batch_id_b": batch_id_b,
            "representative_id": representative,
            "manual_override": True
        }
    }), 200
