from flask import Blueprint
from app.errors import error

core_bp = Blueprint("core", __name__)

@core_bp.get("/health")
def health():
    return {"status": "ok", "service": "book-notes"}

@core_bp.app_errorhandler(404)
def handle_404(e):
    return error("NOT_FOUND", "Resource not found.", 404)

@core_bp.app_errorhandler(405)
def handle_405(e):
    return error("METHOD_NOT_ALLOWED", "Method not allowed.", 405)

@core_bp.app_errorhandler(500)
def handle_500(e):
    return error("INTERNAL_ERROR", "Internal server error.", 500)
