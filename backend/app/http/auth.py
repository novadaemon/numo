"""Authentication module.

Two ways to authenticate are accepted on every protected endpoint:

1. Session cookie (used by the frontend): obtained via ``POST /auth/login``.
   It is a signed (not encrypted) Flask session cookie flagged ``HttpOnly``,
   so JavaScript cannot read it. The password is never stored in it.
2. HTTP Basic Auth (used by cURL / scripts): ``Authorization: Basic ...``.
"""
import hashlib
import hmac
import os

from flask import current_app, jsonify, request, session
from flask_httpauth import HTTPBasicAuth

auth = HTTPBasicAuth()

SESSION_USER_KEY = 'user'
SESSION_FINGERPRINT_KEY = 'fp'
UNSAFE_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}


def _expected_credentials():
    return os.getenv('NUMO_USERNAME', 'admin'), os.getenv('NUMO_PASSWORD', 'admin')


def check_credentials(username, password):
    """Return True if username/password match the configured credentials."""
    expected_username, expected_password = _expected_credentials()
    username_ok = hmac.compare_digest(str(username).encode(), expected_username.encode())
    password_ok = hmac.compare_digest(str(password).encode(), expected_password.encode())
    return username_ok and password_ok


def _credentials_fingerprint():
    """Fingerprint of the current credentials.

    Stored in the session so that changing NUMO_USERNAME / NUMO_PASSWORD
    invalidates every existing session.
    """
    username, password = _expected_credentials()
    key = current_app.secret_key
    key = key.encode() if isinstance(key, str) else key
    message = f'{username}:{password}'.encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def start_session(username):
    """Log the user in by issuing a fresh session cookie."""
    session.clear()
    session.permanent = True
    session[SESSION_USER_KEY] = username
    session[SESSION_FINGERPRINT_KEY] = _credentials_fingerprint()


def end_session():
    """Log the user out by clearing the session cookie."""
    session.clear()


def get_session_user():
    """Return the username of a valid session, or None."""
    username = session.get(SESSION_USER_KEY)
    fingerprint = session.get(SESSION_FINGERPRINT_KEY)
    if not username or not fingerprint:
        return None
    if not hmac.compare_digest(fingerprint, _credentials_fingerprint()):
        return None
    return username


def _is_allowed_origin():
    """CSRF protection for cookie-authenticated, state-changing requests.

    Browsers always send the Origin header on cross-origin and unsafe requests,
    so a request carrying the session cookie must come from an allowed origin.
    """
    origin = request.headers.get('Origin')
    return origin is not None and origin in current_app.config.get('ALLOWED_ORIGINS', [])


@auth.verify_password
def verify_password(username, password):
    """Authenticate the request via Basic Auth credentials or the session cookie.

    Flask-HTTPAuth calls this with empty strings when there is no
    Authorization header, in which case the session cookie is checked.

    Returns:
        The authenticated username, or None if authentication fails.
    """
    if username or password:
        return username if check_credentials(username, password) else None

    session_user = get_session_user()
    if session_user is None:
        return None
    if request.method in UNSAFE_METHODS and not _is_allowed_origin():
        return None
    return session_user


@auth.error_handler
def auth_error(status):
    """Handle authentication errors by returning an Unauthorized response.

    Args:
        status: HTTP status code from Flask-HTTPAuth

    Returns:
        JSON error response with the appropriate authentication challenge
    """
    response = jsonify({'error': 'Unauthorized. Please provide valid credentials.'})
    response.status_code = status or 401
    response.headers['WWW-Authenticate'] = 'Basic realm="Authentication Required"'
    return response
