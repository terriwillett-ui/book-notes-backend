from functools import wraps
import jwt
from flask import current_app, g, jsonify, request
from app.models import User

def _unauthorized(message):
    return jsonify({"code": "UNAUTHORIZED", "message": message}), 401

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return _unauthorized("Authorization token is required.")
        token = header[7:].strip()
        if not token:
            return _unauthorized("Authorization token is required.")
        try:
            claims = jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"], options={"require": ["exp", "sub"]})
        except jwt.ExpiredSignatureError:
            return _unauthorized("Token has expired.")
        except jwt.InvalidTokenError:
            return _unauthorized("Token is invalid.")
        try:
            user_id = int(claims.get("sub"))
        except (TypeError, ValueError):
            return _unauthorized("Token is invalid.")
        user = User.query.get(user_id)
        if user is None:
            return _unauthorized("Token is invalid.")
        g.current_user = user
        g.user_id = user.id
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if getattr(g, "current_user", None) is None:
            return jsonify({"code": "UNAUTHORIZED", "message": "Authorization token is required."}), 401
        if g.current_user.role != "admin":
            return jsonify({"code": "FORBIDDEN", "message": "Admin access is required."}), 403
        return view(*args, **kwargs)
    return wrapped
