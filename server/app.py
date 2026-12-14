from datetime import date, datetime
from decimal import Decimal

from flask import Flask, jsonify
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS

from config import DEV_SECRET, Config
from extensions import bcrypt, db, migrate
from utils.errors import register_error_handlers


def _json_default(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return DefaultJSONProvider.default(value)


class AppJSONProvider(DefaultJSONProvider):
    default = staticmethod(_json_default)  # ISO dates instead of Flask's HTTP-date format


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.json = AppJSONProvider(app)

    if app.config["SECRET_KEY"] == DEV_SECRET and not (app.debug or app.testing):
        raise RuntimeError("Set SECRET_KEY in your environment (.env locally, dashboard vars on Render).")

    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    import models  # noqa: F401  (registers every table with Flask-Migrate)

    from controllers.admin import bp as admin_bp
    from controllers.auth import bp as auth_bp
    from controllers.products import bp as product_bp
    from controllers.report import bp as report_bp
    from controllers.sales import bp as sale_bp
    from controllers.stock import bp as stock_bp

    for blueprint in (auth_bp, admin_bp, product_bp, stock_bp, sale_bp, report_bp):
        app.register_blueprint(blueprint)

    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    return app