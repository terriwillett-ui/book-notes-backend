import re
from datetime import datetime, timedelta, timezone
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from app.auth import admin_required, login_required
from app.extensions import db
from app.models import User

bp = Blueprint("api", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def error(code, message, status):
    return jsonify({"code": code, "message": message}), status

@bp.get("/health")
def health():
    return {"status": "ok", "service": "book-notes"}

@bp.post("/auth/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "JSON body is required.", 400)
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip():
        return error("VALIDATION_ERROR", "Email is required.", 400)
    email = email.strip().lower()
    if len(email) > 255 or not EMAIL_RE.match(email):
        return error("VALIDATION_ERROR", "Email is invalid.", 400)
    if not isinstance(password, str) or not password:
        return error("VALIDATION_ERROR", "Password is required.", 400)
    if len(password) < 8 or len(password) > 128:
        return error("VALIDATION_ERROR", "Password must be 8-128 characters.", 400)
    if db.session.query(User.id).filter_by(email=email).first():
        return error("EMAIL_TAKEN", "Email is already registered.", 409)
    user = User(email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}), 201


@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "JSON body is required.", 400)
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip():
        return error("VALIDATION_ERROR", "Email is required.", 400)
    if not isinstance(password, str) or not password:
        return error("VALIDATION_ERROR", "Password is required.", 400)
    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None or not user.check_password(password):
        return error("INVALID_CREDENTIALS", "Invalid email or password.", 401)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(seconds=current_app.config["JWT_TTL_SECONDS"])},
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )
    return jsonify({
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": current_app.config["JWT_TTL_SECONDS"],
        "user": {"id": user.id, "email": user.email},
    }), 200


@bp.get("/auth/profile")
@login_required
def profile():
    user = g.current_user
    return jsonify({"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}), 200


@bp.patch("/auth/profile")
@login_required
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("VALIDATION_ERROR", "JSON body with email and/or password is required.", 400)
    user = g.current_user
    if "email" in data:
        email = data.get("email")
        if not isinstance(email, str) or not email.strip():
            return error("VALIDATION_ERROR", "Email is required.", 400)
        email = email.strip().lower()
        if len(email) > 255 or not EMAIL_RE.match(email):
            return error("VALIDATION_ERROR", "Email is invalid.", 400)
        existing = User.query.filter_by(email=email).first()
        if existing is not None and existing.id != user.id:
            return error("EMAIL_TAKEN", "Email is already registered.", 409)
        user.email = email
    if "password" in data:
        password = data.get("password")
        if not isinstance(password, str) or not (8 <= len(password) <= 128):
            return error("VALIDATION_ERROR", "Password must be 8-128 characters.", 400)
        user.set_password(password)
    db.session.commit()
    return jsonify({"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}), 200


@bp.get("/admin/users")
@login_required
@admin_required
def list_users_admin():
    users = User.query.order_by(User.id).all()
    return jsonify([{"id": u.id, "email": u.email, "role": u.role} for u in users]), 200
