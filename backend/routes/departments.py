from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import get_current_user, require_role
from extensions import db
from models import Department


departments_bp = Blueprint(
    "departments",
    __name__,
    url_prefix="/departments"
)


def _current_user_or_unauthorized():
    user = get_current_user()
    if user is None:
        return None, (jsonify({"error": "user_not_found_or_inactive"}), 401)
    return user, None


@departments_bp.route("", methods=["GET"])
@jwt_required()
def get_departments():
    user, error = _current_user_or_unauthorized()
    if error:
        return error

    departments = Department.query.filter_by(
        hospital_id=user.hospital_id
    ).order_by(Department.id).all()

    return jsonify({
        "data": [
            {
                "id": department.id,
                "hospital_id": department.hospital_id,
                "name": department.name,
                "code": department.code,
                "description": department.description,
            }
            for department in departments
        ]
    }), 200


@departments_bp.route("", methods=["POST"])
@require_role("admin")
def create_department():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    # Retain compatibility with clients that send hospital_id, but never
    # allow that field to select another tenant.
    requested_hospital_id = data.get("hospital_id")
    if (
        requested_hospital_id is not None
        and str(requested_hospital_id) != str(user.hospital_id)
    ):
        return jsonify({"error": "forbidden_hospital_scope"}), 403

    name = data.get("name")
    code = data.get("code")
    description = data.get("description")

    if not name or not code:
        return jsonify({
            "error": "name and code are required"
        }), 400

    existing = Department.query.filter_by(
        hospital_id=user.hospital_id,
        code=code
    ).first()

    if existing:
        return jsonify({
            "error": "department code already exists for this hospital"
        }), 409

    department = Department(
        hospital_id=user.hospital_id,
        name=name,
        code=code,
        description=description,
    )

    db.session.add(department)
    db.session.commit()

    return jsonify({
        "data": {
            "id": department.id,
            "hospital_id": department.hospital_id,
            "name": department.name,
            "code": department.code,
            "description": department.description,
        }
    }), 201


@departments_bp.route("/<int:department_id>", methods=["PATCH"])
@require_role("admin")
def update_department(department_id):
    user = get_current_user()
    department = Department.query.filter_by(
        id=department_id,
        hospital_id=user.hospital_id
    ).first()

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        department.name = data["name"]

    if "description" in data:
        department.description = data["description"]

    if "code" in data:
        existing = Department.query.filter(
            Department.hospital_id == user.hospital_id,
            Department.code == data["code"],
            Department.id != department.id,
        ).first()

        if existing:
            return jsonify({
                "error": "department code already exists for this hospital"
            }), 409

        department.code = data["code"]

    db.session.commit()

    return jsonify({
        "data": {
            "id": department.id,
            "hospital_id": department.hospital_id,
            "name": department.name,
            "code": department.code,
            "description": department.description,
        }
    }), 200
