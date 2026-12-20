import re
from datetime import datetime, timedelta, timezone
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from app.auth import admin_required, login_required
from app.extensions import db
from app.models import BookNote, User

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


def _note_payload(data, partial=False):
    out = {}
    for field, maxlen in (("title", 200), ("author", 200)):
        if field in data:
            v = data[field]
            if not isinstance(v, str) or not v.strip() or len(v.strip()) > maxlen:
                return None, f"{field.capitalize()} is required and must be 1-{maxlen} characters."
            out[field] = v.strip()
        elif not partial:
            return None, f"{field.capitalize()} is required."
    if "note" in data:
        if not isinstance(data["note"], str) or len(data["note"]) > 5000:
            return None, "Note must be a string up to 5000 characters."
        out["note"] = data["note"]
    elif not partial:
        out["note"] = ""
    if "rating" in data:
        r = data["rating"]
        if r is not None and (not isinstance(r, int) or isinstance(r, bool) or not 1 <= r <= 5):
            return None, "Rating must be an integer 1-5 or null."
        out["rating"] = r
    return out, None

@bp.post("/book_notes")
@login_required
def create_book_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "JSON body is required.", 400)
    vals, msg = _note_payload(data)
    if msg:
        return error("VALIDATION_ERROR", msg, 400)
    note = BookNote(user_id=g.user_id, **vals)
    db.session.add(note); db.session.commit()
    return jsonify(note.to_dict()), 201

@bp.get("/book_notes")
@login_required
def list_book_notes():
    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 20))))
    except ValueError:
        return error("VALIDATION_ERROR", "page and per_page must be integers.", 400)
    q = BookNote.query.filter_by(user_id=g.user_id)
    search = (request.args.get("search") or "").strip()
    if search:
        like = f"%{search}%"
        q = q.filter(db.or_(BookNote.title.ilike(like), BookNote.author.ilike(like)))
    if request.args.get("rating"):
        try:
            q = q.filter_by(rating=int(request.args["rating"]))
        except ValueError:
            return error("VALIDATION_ERROR", "rating must be an integer.", 400)
    total = q.count()
    items = q.order_by(BookNote.created_at.desc(), BookNote.id.desc()).offset((page-1)*per_page).limit(per_page).all()
    return jsonify({"items": [n.to_dict() for n in items], "page": page, "per_page": per_page, "total": total})

def _owned_note(note_id):
    note = BookNote.query.get(note_id)
    if note is None:
        return None, error("NOT_FOUND", "Book note not found.", 404)
    if note.user_id != g.user_id:
        return None, error("FORBIDDEN", "You do not own this book note.", 403)
    return note, None

@bp.get("/book_notes/<int:note_id>")
@login_required
def get_book_note(note_id):
    note, err = _owned_note(note_id)
    return err if err else jsonify(note.to_dict())

@bp.patch("/book_notes/<int:note_id>")
@login_required
def update_book_note(note_id):
    note, err = _owned_note(note_id)
    if err: return err
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("VALIDATION_ERROR", "JSON body is required.", 400)
    vals, msg = _note_payload(data, partial=True)
    if msg: return error("VALIDATION_ERROR", msg, 400)
    for k, v in vals.items(): setattr(note, k, v)
    db.session.commit()
    return jsonify(note.to_dict())

@bp.delete("/book_notes/<int:note_id>")
@login_required
def delete_book_note(note_id):
    note, err = _owned_note(note_id)
    if err: return err
    db.session.delete(note); db.session.commit()
    return "", 204

@bp.app_errorhandler(404)
def handle_404(e):
    return error("NOT_FOUND", "Resource not found.", 404)

@bp.app_errorhandler(405)
def handle_405(e):
    return error("METHOD_NOT_ALLOWED", "Method not allowed.", 405)

@bp.app_errorhandler(500)
def handle_500(e):
    return error("INTERNAL_ERROR", "Internal server error.", 500)
