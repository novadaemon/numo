"""
Rutas para información del sistema (versión, health check, etc).
"""

import os
from flask import Blueprint, jsonify, request
from marshmallow import ValidationError
from pathlib import Path
from ..http.auth import auth, check_credentials, end_session, start_session
from ..http.validation import LoginSchema

system_bp = Blueprint("system", __name__, url_prefix="")


def get_version() -> str:
    """Obtiene la versión actual del proyecto desde backend/.version."""
    # Path from system.py: backend/app/routes/system.py -> backend/.version
    version_file = Path(__file__).parent.parent.parent / ".version"
    if version_file.exists():
        return version_file.read_text(encoding="utf-8").strip()
    return "develop"


@system_bp.route("/version", methods=["GET"])
def get_system_version():
    """
    Obtiene la versión del sistema.
    
    Returns:
        JSON con información de versión:
        {
            "version": "0.1.0",
            "name": "numo",
            "environment": "development"
        }
    """
    return jsonify({
        "version": get_version(),
        "name": "numo",
        "environment": os.getenv("APP_ENV", "production")
    })


@system_bp.route("/auth/login", methods=["POST"])
def login():
    """
    Inicia sesión con usuario y contraseña.

    Si las credenciales son válidas, emite la cookie de sesión `numo_session`
    (HttpOnly, SameSite=Lax). La contraseña nunca se guarda en la cookie.

    Returns:
        200 con {"authenticated": true, "username": "..."},
        401 si las credenciales no son válidas,
        422 si faltan campos.
    """
    try:
        data = LoginSchema().load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    if not check_credentials(data["username"], data["password"]):
        end_session()
        return jsonify({"error": "Invalid username or password"}), 401

    start_session(data["username"])
    return jsonify({"authenticated": True, "username": data["username"]})


@system_bp.route("/auth/logout", methods=["POST"])
def logout():
    """Cierra la sesión eliminando la cookie de sesión."""
    end_session()
    return "", 204


@system_bp.route("/auth/verify", methods=["GET"])
@auth.login_required
def verify_auth():
    """
    Verifica que la petición está autenticada (cookie de sesión o Basic Auth).

    Returns:
        JSON con confirmación:
        {
            "authenticated": true,
            "message": "Credentials verified",
            "username": "admin"
        }
    """
    return jsonify({
        "authenticated": True,
        "message": "Credentials verified",
        "username": auth.current_user()
    })


@system_bp.route("/auth/verify", methods=["OPTIONS"])
def verify_auth_options():
    """
    Maneja solicitudes OPTIONS para CORS preflight en el endpoint /auth/verify.
    No requiere autenticación.
    """
    return jsonify({}), 200
