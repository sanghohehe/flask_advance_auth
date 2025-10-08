import os
from flask import Flask, jsonify
from dotenv import load_dotenv

from config import config_map
from extensions import db, migrate, jwt, limiter, cache
from middleware import before_request_logging, after_request_logging

def create_app(config_name: str | None = None) -> Flask:
    load_dotenv()
    config_name = config_name or os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)

    # Limiter with app default limit from config
    #from flask_limiter.util import ExemptionScope
    limiter.init_app(app)
                # limiter.limit(app.config.get("RATELIMIT_DEFAULT"))(app)
    #try:
        #limiter.exempt("/health", flags=ExemptionScope.APPLICATION)
    #except Exception:
        #pass

    # Middleware hooks
    app.before_request(before_request_logging)
    app.after_request(after_request_logging)

    # Blueprints
    from .blueprints.auth.routes import bp as auth_bp
    from .blueprints.users.routes import bp as users_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(users_bp, url_prefix="/users")
     
    from .blueprints.web.routes import bp as web_bp
    app.register_blueprint(web_bp, url_prefix="/ui")


    # Error handlers
    register_error_handlers(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # Auto-seed admin on first run if enabled
    if os.getenv("AUTO_SEED_ADMIN", "false").lower() in {"1","true","yes"}:
        with app.app_context():
            from .models import User, Role
            db.create_all()
            admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com").lower()
            admin_pw = os.getenv("ADMIN_PASSWORD", "admin123")
            if not User.query.filter_by(email=admin_email).first():
                r_admin = Role.query.filter_by(name="admin").first()
                if not r_admin:
                    r_admin = Role(name="admin")
                    db.session.add(r_admin)
                admin = User(email=admin_email)
                admin.set_password(admin_pw)
                admin.roles.append(r_admin)
                db.session.add(admin)
                db.session.commit()
                print(f"[seed] Created admin {admin_email} / {admin_pw}")

    return app

def register_error_handlers(app: Flask):
    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error="Not Found"), 404

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify(error="Too Many Requests", detail=str(e.description)), 429
