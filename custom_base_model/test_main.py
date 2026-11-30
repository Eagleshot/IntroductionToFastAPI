import pytest
from fastapi.testclient import TestClient

from main import app, items

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_list():
    """Start every test with an empty shopping list."""
    items.clear()


def test_create_item():
    response = client.post("/items", json={"name": "milk", "price": 3.5})
    assert response.status_code == 201
    assert response.json() == {"name": "milk", "description": None, "price": 3.5, "quantity": 1}


def test_list_items_with_limit():
    for name in ["apple", "milk", "bread"]:
        client.post("/items", json={"name": name, "price": 1.0})
    response = client.get("/items?limit=2")
    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["apple", "milk"]


def test_get_missing_item():
    response = client.get("/items/99")
    assert response.status_code == 404


def test_negative_price_is_rejected():
    response = client.post("/items", json={"name": "milk", "price": -1})
    assert response.status_code == 422


def test_delete_item():
    client.post("/items", json={"name": "milk", "price": 3.5})
    response = client.delete("/items/0")
    assert response.status_code == 200
    assert response.json() == []
