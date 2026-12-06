"""Auto-generated usernames must not collide with existing ones."""

from datetime import datetime, timezone
from unittest.mock import patch

from routes.auth import _unique_username


def _verified_otp(db, email):
    db.email_otps.insert_one(
        {"email": email, "verified": True, "verified_at": datetime.now(timezone.utc)}
    )


def _signup(client, db, email, password):
    _verified_otp(db, email)
    return client.post(
        "/api/auth/set-password",
        json={"email": email, "password": password, "purpose": "signup"},
    )


def test_unique_username_returns_base_when_free(mock_db):
    assert _unique_username("alice") == "alice"


def test_unique_username_adds_first_free_suffix(mock_db):
    mock_db.users.insert_many([{"username": "alice"}, {"username": "alice2"}])
    assert _unique_username("alice") == "alice3"


def test_unique_username_escapes_regex_characters(mock_db):
    mock_db.users.insert_one({"username": "axb"})
    assert _unique_username("a.b") == "a.b"


def test_signup_with_same_email_prefix_gets_unique_username(client, mock_db):
    first_resp = _signup(client, mock_db, "alice@gmail.com", "password-one-111")
    second_resp = _signup(client, mock_db, "alice@outlook.com", "password-two-222")
    assert first_resp.status_code == 200
    assert second_resp.status_code == 200

    first = mock_db.users.find_one({"email": "alice@gmail.com"})
    second = mock_db.users.find_one({"email": "alice@outlook.com"})
    assert first["username"] == "alice"
    assert second["username"] == "alice2"


def test_second_user_can_log_in_with_generated_username(client, mock_db):
    _signup(client, mock_db, "alice@gmail.com", "password-one-111")
    _signup(client, mock_db, "alice@outlook.com", "password-two-222")

    resp = client.post(
        "/api/auth/login", json={"username": "alice2", "password": "password-two-222"}
    )
    assert resp.status_code == 200

    # The first user's account must not collect the second user's attempts
    first = mock_db.users.find_one({"email": "alice@gmail.com"})
    assert first.get("failed_login_attempts", 0) == 0


def test_failed_login_as_second_user_does_not_lock_first_user(client, mock_db):
    _signup(client, mock_db, "alice@gmail.com", "password-one-111")
    _signup(client, mock_db, "alice@outlook.com", "password-two-222")

    resp = client.post(
        "/api/auth/login", json={"username": "alice2", "password": "wrong-password"}
    )
    assert resp.status_code == 401

    # The failed attempt is counted on alice2, not on alice
    first = mock_db.users.find_one({"email": "alice@gmail.com"})
    second = mock_db.users.find_one({"email": "alice@outlook.com"})
    assert first.get("failed_login_attempts", 0) == 0
    assert second.get("failed_login_attempts", 0) == 1


@patch("routes.auth.id_token.verify_oauth2_token")
def test_google_signup_gets_unique_username(mock_verify, client, mock_db):
    mock_db.users.insert_one({"email": "alice@gmail.com", "username": "alice"})
    mock_verify.return_value = {
        "email": "alice@outlook.com",
        "email_verified": True,
        "sub": "google-sub-1",
    }

    resp = client.post("/api/auth/google", json={"id_token": "fake-token"})
    assert resp.status_code == 200

    user = mock_db.users.find_one({"email": "alice@outlook.com"})
    assert user["username"] == "alice2"
