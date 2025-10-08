from flask import request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
)
from sqlalchemy.exc import IntegrityError

from . import bp
from extensions import db
from app.models import User, Role

@bp.post("/register")
def register():
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")
    if not email or not password:
        return jsonify(error="email & password required"), 400

    user = User(email=email)
    user.set_password(password)

    role_user = Role.query.filter_by(name="user").first()
    if not role_user:
        role_user = Role(name="user")
        db.session.add(role_user)

    user.roles.append(role_user)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Email already exists"), 409

    return jsonify(message="registered", id=user.id), 201

@bp.post("/login")
def login():
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify(error="Invalid credentials"), 401

    identity = str(user.id)
    access = create_access_token(identity=identity)
    refresh = create_refresh_token(identity=identity)
    return jsonify(access_token=access, refresh_token=refresh)

@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    identity = str(get_jwt_identity())
    access = create_access_token(identity=identity)
    return jsonify(access_token=access)
