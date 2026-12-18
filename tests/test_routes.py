"""Smoke tests for the public routes of the JSON API.

The server-rendered pages (/, /profile, /admin, /register, /forgot_password,
/logout) were removed when the UI moved to the React frontend. Auth is JWT
based, so logout is handled client-side by discarding the token.
"""

import pytest
from bson import ObjectId

from utils.jwt_auth import create_access_token


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_returns_profile(client, mock_db, app):
    user_id = ObjectId()
    mock_db.users.insert_one(
        {"_id": user_id, "username": "alice", "email": "alice@example.com", "role": "user"}
    )
    with app.app_context():
        token = create_access_token(user_id=str(user_id), role="user")

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    data = response.get_json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert data["has_password"] is False


@pytest.mark.parametrize("path", ["/api/admin/dashboard", "/api/admin/users"])
def test_admin_routes_require_token(client, path):
    response = client.get(path)
    assert response.status_code == 401


@pytest.mark.parametrize("path", ["/api/admin/dashboard", "/api/admin/users"])
def test_admin_routes_reject_regular_users(client, app, path):
    with app.app_context():
        token = create_access_token(user_id="regular_user", role="user")

    response = client.get(path, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


@pytest.mark.parametrize(
    "path", ["/", "/profile", "/admin", "/register", "/forgot_password", "/logout"]
)
def test_legacy_html_pages_are_gone(client, path):
    response = client.get(path)
    assert response.status_code == 404
