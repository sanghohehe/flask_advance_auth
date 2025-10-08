from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from extensions import db
from app.models import User

def require_role(role_name: str):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = db.session.get(User, get_jwt_identity())
            if not user or not user.has_role(role_name):
                return jsonify(error="Forbidden", required_role=role_name), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
