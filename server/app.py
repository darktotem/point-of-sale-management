from datetime import date, datetime
from decimal import Decimal
from importlib import import_module

from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from flasgger import Swagger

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

    Swagger(app, config={
        "headers": [],
        "specs": [{
            "endpoint": "apispec_1",
            "route": "/apispec_1.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }],
        "swagger_ui": True,
        "swagger_ui_bundle_js": None,
        "swagger_ui_standalone_preset_js": None,
        "swagger_ui_css": None,
        "uiversion": 3,
    }, template={
        "swagger": "2.0",
        "info": {
            "title": "Point of Sale Management API",
            "description": "API documentation for the point-of-sale management server",
            "version": "1.0.0",
        },
        "basePath": "/",
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "Bearer token. Example: Bearer <token>",
            },
        },
    })

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin")
        allowed_origins = app.config["CORS_ORIGINS"]

        if origin and origin in allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Max-Age"] = "600"
            response.headers["Access-Control-Allow-Credentials"] = "true"

        return response

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS":
            origin = request.headers.get("Origin")
            if origin and origin in app.config["CORS_ORIGINS"]:
                response = jsonify({"status": "ok"})
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Vary"] = "Origin"
                response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
                response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
                response.headers["Access-Control-Max-Age"] = "600"
                response.headers["Access-Control-Allow-Credentials"] = "true"
                return response, 200



    if app.config["SECRET_KEY"] == DEV_SECRET and not (app.debug or app.testing):
        raise RuntimeError("Set SECRET_KEY in your environment (.env locally, dashboard vars on Render).")

    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    import_module("models")  # Register every model table with Flask-Migrate.

    from controllers.admin import admin_bp
    from controllers.alert import alerts_bp
    from controllers.auth import auth_bp
    from controllers.branch import branches_bp
    from controllers.customer import customers_bp
    from controllers.products import products_bp
    from controllers.report import reports_bp
    from controllers.sales import sales_bp
    from controllers.shift import shifts_bp
    from controllers.stock import stock_bp
    from controllers.stock_count import stock_counts_bp
    from controllers.sync_controller import sync_bp
    from controllers.transfer import transfers_bp
    from controllers.void import void_bp
    imports_bp = import_module("controllers.import").imports_bp

    for blueprint in (
        auth_bp,
        admin_bp,
        branches_bp,
        products_bp,
        stock_bp,
        sales_bp,
        void_bp,
        reports_bp,
        alerts_bp,
        customers_bp,
        shifts_bp,
        stock_counts_bp,
        transfers_bp,
        imports_bp,
        sync_bp,
    ):
        app.register_blueprint(blueprint)

    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    return app