from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from extensions import db
from models import User


def get_current_user():
    """Resolve the active user from the verified JWT identity.

    Hospital scope is always read from the database, not trusted from a
    client-supplied value or a potentially stale JWT claim.
    """
    identity = get_jwt_identity()

    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None

    user = db.session.get(User, user_id)

    if user is None or not user.is_active:
        return None

    return user


def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = get_current_user()

            if user is None:
                return jsonify({"error": "user_not_found_or_inactive"}), 401

            if user.role.name not in allowed_roles:
                return jsonify({"error": "forbidden"}), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator
