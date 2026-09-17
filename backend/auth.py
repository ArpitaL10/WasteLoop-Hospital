from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, jwt_required


def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()

            if claims.get("role") not in allowed_roles:
                return jsonify({"error": "forbidden"}), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator