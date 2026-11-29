"""Flask application factory."""
import os
import secrets
from datetime import timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
from .database import init_db
from .http.auth import auth


def configure_session(app):
    """Configure the signed session cookie used to authenticate the frontend."""
    secret_key = os.getenv('NUMO_SECRET_KEY')
    if not secret_key:
        # Sessions will not survive a restart (and differ between workers)
        print("[AUTH] WARNING: NUMO_SECRET_KEY is not set; using a random key")
        secret_key = secrets.token_hex(32)

    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_NAME='numo_session',
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        # Secure cookies require HTTPS; plain HTTP is only expected in development
        SESSION_COOKIE_SECURE=os.getenv('APP_ENV', 'production') != 'development',
        PERMANENT_SESSION_LIFETIME=timedelta(
            days=int(os.getenv('NUMO_SESSION_DAYS', '30'))
        ),
    )


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # Get allowed origins from environment variable
    allowed_origins = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:5173"
    ).split(",")
    allowed_origins = [origin.strip() for origin in allowed_origins]
    app.config['ALLOWED_ORIGINS'] = allowed_origins

    configure_session(app)

    # Configure CORS for frontend development
    CORS(app, resources={
        r"/*": {
            "origins": allowed_origins,
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True,
            "max_age": 3600,
            "expose_headers": ["Content-Type"]
        }
    })

    # Additional CORS handler for preflight requests
    @app.before_request
    def handle_preflight():
        """Manejo explícito de solicitudes OPTIONS (preflight)."""
        if request.method == "OPTIONS":
            return jsonify({}), 200

    # Ensure data directory exists for SQLite
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
    os.makedirs(data_dir, exist_ok=True)

    # Import models to ensure they're registered with SQLAlchemy
    # Must import BEFORE init_db() to register models
    from .models import Category, Place, Debit, Credit, Concept  # noqa: F401

    # Initialize database
    with app.app_context():
        try:
            init_db()
            print("[DB] Database initialized successfully")
        except Exception as e:
            print(f"[DB] Error initializing database: {e}")
            raise

    # Register main blueprint
    from .main import bp as main_bp
    app.register_blueprint(main_bp)

    # Register API blueprints
    from .routes import blueprints
    for bp in blueprints:
        app.register_blueprint(bp)

    return app
