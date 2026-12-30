from unittest.mock import patch
import pytest

from app import create_app
from app.services.auth_service import hash_password, verify_password
from app.services.rule_engine import classify_complaint


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret"
    with app.test_client() as c:
        yield c


def test_health_and_index(client):
    res = client.get("/")
    assert res.status_code == 200
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"


def test_password_hashing():
    hashed = hash_password("SmartCity@123")
    assert hashed != "SmartCity@123"
    assert verify_password(hashed, "SmartCity@123") is True
    assert verify_password(hashed, "wrong") is False


def test_rule_engine_categories_and_priorities():
    r1 = classify_complaint("Exposed live wire near streetlight", "Danger of electrocution on Main Rd")
    assert r1["suggested_category"] == "Streetlight Maintenance"
    assert r1["priority"] == "Critical"

    r2 = classify_complaint("Pipe burst", "Major water leakage flooding the street")
    assert r2["suggested_category"] == "Water Supply and Leakage"
    assert r2["priority"] == "High"

    r3 = classify_complaint("Faded road sign", "Minor paint fade on small street")
    assert r3["priority"] == "Low"

    r4 = classify_complaint("Overflowing garbage bin", "Trash not collected")
    assert r4["suggested_category"] == "Waste Management"


def test_rbac_unauthenticated_and_wrong_role(client):
    # Unauthenticated API returns 401
    res = client.get("/api/complaints")
    assert res.status_code == 401

    # Unauthenticated page redirects to login
    res = client.get("/citizen/dashboard")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]

    # Citizen trying to access admin API/route is blocked
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "citizen"
        sess["full_name"] = "Test Citizen"
        sess["email"] = "c@example.com"

    res = client.get("/admin/dashboard")
    assert res.status_code == 302
    assert "/citizen/dashboard" in res.headers["Location"]


def test_api_login_and_classify(client):
    hashed = hash_password("Secret123")
    fake_user = {
        "id": 10,
        "full_name": "Citizen One",
        "email": "citizen1@example.com",
        "password_hash": hashed,
        "role": "citizen",
        "department_id": None,
        "is_active": True,
    }
    with patch("app.routes.auth.get_user_by_email", return_value=fake_user):
        res = client.post("/api/auth/login", json={"email": "citizen1@example.com", "password": "Secret123"})
        assert res.status_code == 200
        assert res.get_json()["role"] == "citizen"

    res = client.post("/api/classify", json={"title": "Deep pothole on 5th Ave", "description": "Urgent road hazard"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["suggested_category"] == "Road and Infrastructure Maintenance"
    assert data["priority"] == "High"


def test_citizen_complaint_submission_flow(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 10
        sess["role"] = "citizen"
        sess["full_name"] = "Citizen One"
        sess["email"] = "citizen1@example.com"

    fake_cats = [{"id": 1, "name": "Waste Management", "default_department_id": 1}]
    with patch("app.routes.citizen.list_categories", return_value=fake_cats), \
         patch("app.routes.citizen.get_category_by_id", return_value=fake_cats[0]), \
         patch("app.routes.citizen.get_category_by_name", return_value=fake_cats[0]), \
         patch("app.routes.citizen.create_complaint", return_value=(42, "SC-1234ABCD")), \
         patch("app.routes.citizen.create_notification") as mock_notif:
        res = client.post(
            "/citizen/complaints/new",
            data={
                "title": "Garbage overflow",
                "description": "Overflowing garbage bin near park",
                "location": "Central Park Gate 2",
                "category_id": "1",
                "auto_classify": "on",
            },
        )
        assert res.status_code == 302
        assert "/citizen/complaints/42" in res.headers["Location"]
        mock_notif.assert_called_once()
