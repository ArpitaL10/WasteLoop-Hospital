from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from auth import require_role
from extensions import db
from models import Department, Hospital


departments_bp = Blueprint(
    "departments",
    __name__,
    url_prefix="/departments"
)


@departments_bp.route("", methods=["GET"])
@jwt_required()
def get_departments():
    departments = Department.query.order_by(Department.id).all()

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
    data = request.get_json() or {}

    hospital_id = data.get("hospital_id")
    name = data.get("name")
    code = data.get("code")
    description = data.get("description")

    if not hospital_id or not name or not code:
        return jsonify({
            "error": "hospital_id, name and code are required"
        }), 400

    hospital = db.session.get(Hospital, hospital_id)

    if not hospital:
        return jsonify({
            "error": "hospital not found"
        }), 404

    existing = Department.query.filter_by(
        hospital_id=hospital_id,
        code=code
    ).first()

    if existing:
        return jsonify({
            "error": "department code already exists for this hospital"
        }), 409

    department = Department(
        hospital_id=hospital_id,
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
    department = db.session.get(Department, department_id)

    if not department:
        return jsonify({
            "error": "department not found"
        }), 404

    data = request.get_json() or {}

    if "name" in data:
        department.name = data["name"]

    if "description" in data:
        department.description = data["description"]

    if "code" in data:
        existing = Department.query.filter(
            Department.hospital_id == department.hospital_id,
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