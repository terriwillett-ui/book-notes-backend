import re
from datetime import datetime, timedelta, timezone
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from app.auth import admin_required, login_required
from app.errors import error
from app.extensions import db
from app.models import BookNote, User
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

book_notes_bp = Blueprint("book_notes", __name__)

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

@book_notes_bp.post("/book_notes")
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

@book_notes_bp.get("/book_notes")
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

@book_notes_bp.get("/book_notes/<int:note_id>")
@login_required
def get_book_note(note_id):
    note, err = _owned_note(note_id)
    return err if err else jsonify(note.to_dict())

@book_notes_bp.patch("/book_notes/<int:note_id>")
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

@book_notes_bp.delete("/book_notes/<int:note_id>")
@login_required
def delete_book_note(note_id):
    note, err = _owned_note(note_id)
    if err: return err
    db.session.delete(note); db.session.commit()
    return "", 204
