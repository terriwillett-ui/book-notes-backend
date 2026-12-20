from flask import Flask
from app.config import config_by_name
from app.extensions import db, migrate
from app.blueprints.auth import auth_bp
from app.blueprints.book_notes import book_notes_bp
from app.blueprints.core import core_bp
from app import models  # noqa: F401

def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    app.config["CONFIG_NAME"] = config_name
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(core_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(book_notes_bp)
    return app
