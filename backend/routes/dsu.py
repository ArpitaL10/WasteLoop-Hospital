from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from models import WasteBatch
from services.dsu_service import (
    find_representative,
    union,
    get_group,
    get_all_groups,
)

dsu_bp = Blueprint("dsu", __name__)


def batch_ids(batches):
    return [batch.id for batch in batches]


@dsu_bp.get("/dsu/groups")
@jwt_required()
def groups():
    return jsonify({
        "data": get_all_groups()
    }), 200


@dsu_bp.get("/dsu/find/<int:batch_id>")
@jwt_required()
def find(batch_id):
    representative = find_representative(batch_id)

    if representative is None:
        return jsonify({
            "error": "batch_not_found"
        }), 404

    return jsonify({
        "data": {
            "batch_id": batch_id,
            "representative_id": representative
        }
    }), 200


@dsu_bp.get("/dsu/group/<int:batch_id>")
@jwt_required()
def group(batch_id):
    batches = get_group(batch_id)

    if not batches:
        return jsonify({
            "error": "batch_not_found"
        }), 404

    representative = find_representative(batch_id)

    return jsonify({
        "data": {
            "representative_id": representative,
            "batch_ids": batch_ids(batches)
        }
    }), 200


@dsu_bp.post("/dsu/union")
@jwt_required()
def manual_union():
    data = request.get_json(silent=True) or {}

    batch_id_a = data.get("batch_id_a")
    batch_id_b = data.get("batch_id_b")

    if batch_id_a is None or batch_id_b is None:
        return jsonify({
            "error": "batch_id_a and batch_id_b are required"
        }), 400

    batch_a = WasteBatch.query.get(batch_id_a)
    batch_b = WasteBatch.query.get(batch_id_b)

    if batch_a is None or batch_b is None:
        return jsonify({
            "error": "batch_not_found"
        }), 404

    representative = union(batch_id_a, batch_id_b)

    return jsonify({
        "data": {
            "batch_id_a": batch_id_a,
            "batch_id_b": batch_id_b,
            "representative_id": representative,
            "manual_override": True
        }
    }), 200