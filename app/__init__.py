from flask import Flask
from app.config import config_by_name
from app.extensions import db, migrate
from app.routes import bp
from app import models  # noqa: F401

def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    app.config["CONFIG_NAME"] = config_name
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(bp)
    return app
