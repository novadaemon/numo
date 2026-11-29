"""Tests for session-cookie authentication (/auth/login, /auth/logout)."""
import json

import pytest

ALLOWED_ORIGIN = 'http://localhost:5173'
COOKIE_NAME = 'numo_session'


@pytest.fixture
def credentials(monkeypatch):
    monkeypatch.setenv('NUMO_USERNAME', 'admin')
    monkeypatch.setenv('NUMO_PASSWORD', 's3cret-pass')
    return {'username': 'admin', 'password': 's3cret-pass'}


@pytest.fixture
def logged_in_client(unauthenticated_client, credentials):
    response = unauthenticated_client.post('/auth/login', json=credentials)
    assert response.status_code == 200
    return unauthenticated_client


def _session_cookie_header(response):
    cookies = [c for c in response.headers.getlist('Set-Cookie') if c.startswith(f'{COOKIE_NAME}=')]
    assert len(cookies) == 1
    return cookies[0]


class TestLogin:
    def test_login_with_valid_credentials(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post('/auth/login', json=credentials)

        assert response.status_code == 200
        assert json.loads(response.data) == {'authenticated': True, 'username': 'admin'}

    def test_login_sets_httponly_samesite_cookie(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post('/auth/login', json=credentials)

        cookie = _session_cookie_header(response)
        assert 'HttpOnly' in cookie
        assert 'SameSite=Lax' in cookie
        assert 'Expires=' in cookie

    def test_login_cookie_does_not_contain_password(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post('/auth/login', json=credentials)

        assert credentials['password'] not in _session_cookie_header(response)
        assert credentials['password'] not in response.get_data(as_text=True)

    def test_login_with_invalid_credentials(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post(
            '/auth/login', json={'username': 'admin', 'password': 'wrong'}
        )

        assert response.status_code == 401
        assert unauthenticated_client.get('/auth/verify').status_code == 401

    def test_login_with_invalid_username(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post(
            '/auth/login', json={'username': 'other', 'password': credentials['password']}
        )

        assert response.status_code == 401

    @pytest.mark.parametrize('body', [{}, {'username': 'admin'}, {'password': 'x'},
                                      {'username': '', 'password': ''}])
    def test_login_with_missing_fields(self, unauthenticated_client, credentials, body):
        response = unauthenticated_client.post('/auth/login', json=body)

        assert response.status_code == 422
        assert 'errors' in json.loads(response.data)

    def test_login_without_json_body(self, unauthenticated_client, credentials):
        response = unauthenticated_client.post('/auth/login', data='not json')

        assert response.status_code == 422

    def test_failed_login_clears_existing_session(self, logged_in_client):
        response = logged_in_client.post(
            '/auth/login', json={'username': 'admin', 'password': 'wrong'}
        )

        assert response.status_code == 401
        assert logged_in_client.get('/auth/verify').status_code == 401


class TestSessionAuthentication:
    def test_verify_with_session_cookie(self, logged_in_client):
        response = logged_in_client.get('/auth/verify')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['authenticated'] is True
        assert data['username'] == 'admin'

    def test_get_protected_endpoint_with_session_cookie(self, logged_in_client):
        response = logged_in_client.get('/categories')

        assert response.status_code == 200

    def test_unsafe_request_with_allowed_origin(self, logged_in_client):
        response = logged_in_client.post(
            '/categories', json={'name': 'Food'}, headers={'Origin': ALLOWED_ORIGIN}
        )

        assert response.status_code == 201

    def test_unsafe_request_without_origin_is_rejected(self, logged_in_client):
        """CSRF protection: cookie-authenticated writes must come from an allowed origin."""
        response = logged_in_client.post('/categories', json={'name': 'Food'})

        assert response.status_code == 401

    def test_unsafe_request_with_foreign_origin_is_rejected(self, logged_in_client):
        response = logged_in_client.delete(
            '/categories/1', headers={'Origin': 'http://evil.example.com'}
        )

        assert response.status_code == 401

    def test_tampered_cookie_is_rejected(self, logged_in_client):
        cookie = logged_in_client.get_cookie(COOKIE_NAME)
        logged_in_client.set_cookie(COOKIE_NAME, cookie.value[:-2] + 'xx')

        assert logged_in_client.get('/auth/verify').status_code == 401

    def test_changing_password_invalidates_session(self, logged_in_client, monkeypatch):
        monkeypatch.setenv('NUMO_PASSWORD', 'new-password')

        assert logged_in_client.get('/auth/verify').status_code == 401

    def test_invalid_basic_auth_takes_precedence_over_session(self, logged_in_client):
        response = logged_in_client.get(
            '/auth/verify', headers={'Authorization': 'Basic aW52YWxpZDppbnZhbGlk'}
        )

        assert response.status_code == 401


class TestLogout:
    def test_logout_ends_session(self, logged_in_client):
        response = logged_in_client.post('/auth/logout')

        assert response.status_code == 204
        assert logged_in_client.get_cookie(COOKIE_NAME) is None
        assert logged_in_client.get('/auth/verify').status_code == 401

    def test_logout_without_session(self, unauthenticated_client):
        response = unauthenticated_client.post('/auth/logout')

        assert response.status_code == 204
