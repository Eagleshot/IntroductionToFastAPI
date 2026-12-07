import os
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

# main.py needs a secret key. Set one for the tests, before main.py is imported.
os.environ.setdefault("SECRET_KEY", "test-secret-key-only-for-tests-0123456789")

import main  # noqa: E402

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def empty_data():
    """Start every test without users and items."""
    main.users.clear()
    main.items.clear()


def register_and_login(username: str, password: str = "secret-password") -> dict:
    """Register a user, log in and return the header to send with authenticated requests."""
    client.post("/users", json={"username": username, "password": password})
    response = client.post("/token", data={"username": username, "password": password})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_token(username: str, key: str = main.SECRET_KEY, minutes: int = 30) -> dict:
    """Create a token directly (to test expired or forged tokens)."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    token = jwt.encode({"sub": username, "exp": expires}, key, algorithm=main.ALGORITHM)
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login():
    response = client.post("/users", json={"username": "anna", "password": "secret-password"})
    assert response.status_code == 201
    assert response.json() == {"username": "anna"}

    headers = register_and_login("anna")
    assert client.get("/users/me", headers=headers).json() == {"username": "anna"}


def test_password_is_hashed():
    client.post("/users", json={"username": "anna", "password": "secret-password"})
    assert "secret-password" not in main.users["anna"]
    assert main.users["anna"].startswith("$argon2")


def test_username_taken():
    client.post("/users", json={"username": "anna", "password": "secret-password"})
    response = client.post("/users", json={"username": "anna", "password": "other-password"})
    assert response.status_code == 409


def test_short_password_is_rejected():
    response = client.post("/users", json={"username": "anna", "password": "123"})
    assert response.status_code == 422


def test_wrong_password_and_unknown_user_get_same_error():
    client.post("/users", json={"username": "anna", "password": "secret-password"})
    wrong_password = client.post("/token", data={"username": "anna", "password": "wrong-password"})
    unknown_user = client.post("/token", data={"username": "nobody", "password": "secret-password"})
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_items_require_login():
    assert client.get("/items").status_code == 401
    assert client.post("/items", json={"name": "milk", "price": 3.5}).status_code == 401


def test_users_only_see_their_own_items():
    anna = register_and_login("anna")
    ben = register_and_login("ben")
    client.post("/items", json={"name": "milk", "price": 3.5}, headers=anna)

    assert [item["name"] for item in client.get("/items", headers=anna).json()] == ["milk"]
    assert client.get("/items", headers=ben).json() == []
    assert client.get("/items/0", headers=ben).status_code == 404
    assert client.delete("/items/0", headers=ben).status_code == 404
    assert client.get("/items/0", headers=anna).status_code == 200  # Still there


def test_negative_index_is_not_found():
    anna = register_and_login("anna")
    client.post("/items", json={"name": "milk", "price": 3.5}, headers=anna)
    assert client.get("/items/-1", headers=anna).status_code == 404


def test_expired_token_is_rejected():
    client.post("/users", json={"username": "anna", "password": "secret-password"})
    response = client.get("/items", headers=make_token("anna", minutes=-1))
    assert response.status_code == 401


def test_forged_token_is_rejected():
    """A token signed with another key (e.g. made up by an attacker) must not work."""
    client.post("/users", json={"username": "anna", "password": "secret-password"})
    headers = make_token("anna", key="a-key-guessed-by-an-attacker-0123456789")
    assert client.get("/items", headers=headers).status_code == 401
