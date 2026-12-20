import re
from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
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
    user = User(email=email, password_hash=generate_password_hash(password, method="pbkdf2:sha256"))
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}), 201
