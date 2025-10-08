from flask import jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from . import bp
from extensions import db, cache, limiter
from app.models import User, Role
from app.utils import require_role

@bp.get("/me")
@jwt_required()
def me():
    uid = int(get_jwt_identity())
    current_user = db.session.get(User, uid)
    return jsonify(id=current_user.id, email=current_user.email,
                   roles=[r.name for r in current_user.roles])

@bp.get("")
@jwt_required()
@require_role("admin")
def list_users():
    users = User.query.order_by(User.id.desc()).all()
    return jsonify([
        {"id": u.id, "email": u.email, "roles": [r.name for r in u.roles]}
        for u in users
    ])

@bp.post("/roles")
@jwt_required()
@require_role("admin")
def add_role():
    data = request.get_json(force=True)
    user_id = data.get("user_id")
    role_name = (data.get("role") or "").strip()

    user = db.session.get(User, user_id)
    if not user:
        return {"error": "User not found"}, 404

    role = Role.query.filter_by(name=role_name).first()
    if not role:
        role = Role(name=role_name)
        db.session.add(role)

    if role not in user.roles:
        user.roles.append(role)
        db.session.commit()

    return {"message": "role added", "user_id": user.id, "role": role.name}

# Cached & rate-limited example endpoint
@bp.get("/stats")
@jwt_required()
@limiter.limit("5 per minute")
@cache.cached(timeout=60)
def stats():
    total_users = db.session.scalar(db.select(func.count()).select_from(User))
    admins = (
        db.session.query(User)
        .join(User.roles)
        .filter(Role.name == "admin")
        .count()
    )
    return jsonify(total_users=total_users, admins=admins)
