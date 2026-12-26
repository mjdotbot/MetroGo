"""Run from the metrogo folder with: python -m pytest backend/tests"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as metrogo  # noqa: E402
import fares  # noqa: E402
from models import Base  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@test.local")
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-test-pass")
    # Set TEST_DATABASE_URL to an EMPTY MySQL database to test on MySQL. It is wiped.
    url = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    Base.metadata.drop_all(create_engine(url))
    return metrogo.create_app(url).test_client()


def signup(client, email="asha@example.com", user_type="General"):
    return client.post("/api/signup", json={
        "name": "Asha", "email": email, "password": "password123", "user_type": user_type})


@pytest.mark.parametrize("start,end,stops,rupees", [
    ("Vanaz", "Anand Nagar", 1, 10),
    ("Vanaz", "Paud Phata", 2, 15),
    ("Vanaz", "SNDT College", 3, 20),
    ("Vanaz", "Garware College", 4, 25),
    ("Vanaz", "Deccan Gymkhana", 5, 30),
    ("PMC Bhavan", "Kasba Peth", 2, 15),       # changes line at District Court
    ("Ramwadi", "Swargate", 10, 30),
    ("Swargate", "Ramwadi", 10, 30),
])
def test_fares(start, end, stops, rupees):
    trip = fares.quote(start, end)
    assert (trip["stops"], trip["fare"]) == (stops, rupees * 100)


def test_discounts():
    assert fares.quote("Vanaz", "Deccan Gymkhana", "General")["fare"] == 2700
    assert fares.quote("Vanaz", "Deccan Gymkhana", "Student")["fare"] == 2250
    assert fares.quote("Vanaz", "Paud Phata", "Student")["fare"] == 1125


def test_guest_pays_full_price_whatever_the_page_sends(client):
    result = client.post("/api/tickets", json={
        "from": "Vanaz", "to": "Swargate", "pay_with": "cash", "fare": 1})
    assert result.status_code == 201 and result.json["fare"] == 3000


def test_bad_stations(client):
    for start, end in [("Vanaz", "Vanaz"), ("Mars", "Vanaz")]:
        assert client.get("/api/fare", query_string={"from": start, "to": end}).status_code == 400


def test_card_journey(client):
    assert signup(client).status_code == 201
    trip = {"from": "Vanaz", "to": "Deccan Gymkhana", "pay_with": "card"}
    assert client.post("/api/tickets", json=trip).status_code == 400       # no card yet
    assert client.post("/api/card").status_code == 201
    assert client.post("/api/card").status_code == 409                     # only one each
    assert client.post("/api/tickets", json=trip).status_code == 400       # empty card
    assert client.post("/api/card/topup", json={"amount": 50}).json["balance"] == 5000
    assert client.post("/api/tickets", json=trip).json["fare"] == 2700
    assert client.get("/api/me").json["card"]["balance"] == 2300
    assert client.post("/api/tickets", json=trip).status_code == 400       # only 23 left
    assert client.get("/api/me").json["card"]["balance"] == 2300           # nothing taken
    assert len(client.get("/api/tickets").json) == 1


@pytest.mark.parametrize("amount", [0, -5, 1.5, "50", True, None, 2001])
def test_bad_topups(client, amount):
    signup(client)
    client.post("/api/card")
    assert client.post("/api/card/topup", json={"amount": amount}).status_code == 400


def test_balance_limit(client):
    signup(client)
    client.post("/api/card")
    codes = [client.post("/api/card/topup", json={"amount": 2000}).status_code for _ in range(3)]
    assert codes == [200, 200, 400]


def test_students_must_be_on_the_list(client):
    assert signup(client, "nobody@example.edu", "Student").status_code == 400
    assert signup(client, "Student1@example.edu", "Student").status_code == 201
    assert client.post("/api/card").json["discount_percent"] == 25


def test_nobody_can_sign_up_as_admin(client):
    assert signup(client, user_type="Admin").status_code == 400


def test_login(client):
    signup(client)
    assert signup(client).status_code == 409
    client.post("/api/logout")
    assert client.get("/api/tickets").status_code == 401
    login = {"email": "asha@example.com", "password": "wrong-password"}
    assert client.post("/api/login", json=login).status_code == 401
    login["password"] = "password123"
    assert client.post("/api/login", json=login).status_code == 200


def test_admin_only(client):
    user_id = signup(client).json["id"]
    client.post("/api/tickets", json={"from": "Vanaz", "to": "Swargate", "pay_with": "cash"})
    assert client.get("/api/admin/summary").status_code == 403
    assert client.delete(f"/api/admin/users/{user_id}").status_code == 403
    client.post("/api/logout")
    assert client.delete(f"/api/admin/users/{user_id}").status_code == 401

    client.post("/api/login", json={"email": "admin@test.local", "password": "admin-test-pass"})
    before = client.get("/api/admin/summary").json
    assert len(before["users"]) == 1 and before["fares_total"] == 3000
    assert client.delete(f"/api/admin/users/{user_id}").status_code == 200
    after = client.get("/api/admin/summary").json
    assert after["users"] == [] and after["ticket_count"] == 1


def test_deleted_users_id_is_never_reused(client):
    # Three browsers: the deleted user, the admin and someone new.
    admin, newcomer = client.application.test_client(), client.application.test_client()
    old_id = signup(client).json["id"]
    admin.post("/api/login", json={"email": "admin@test.local", "password": "admin-test-pass"})
    assert admin.delete(f"/api/admin/users/{old_id}").status_code == 200

    assert signup(newcomer, email="ravi@example.com").json["id"] != old_id
    assert client.get("/api/me").json["user"] is None  # the old login opens nobody's account


def test_private_files_are_not_served(client):
    for path in ["/app.py", "/backend/.env", "/../backend/app.py", "/storage/secret.key"]:
        assert client.get(path).status_code == 404
