"""Тесты API. Нужна запущенная PostgreSQL и созданные таблицы."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
URL = "/api/v1/account-applications"


def headers(role):
    return {"X-Role": role, "X-Actor": "test user"}


def create():
    body = {
        "company_name": "OOO Romashka",
        "inn": "5401234567",
        "currency": "RUB",
        "monthly_turnover": 1000000,
    }
    return client.post(URL, json=body, headers=headers("client"))


def do(application_id, action, role, body=None):
    url = f"{URL}/{application_id}/actions/{action}"
    return client.post(url, json=body or {}, headers=headers(role))


def create_in_checking():
    """Создать заявку и довести её до параллельных проверок."""
    application_id = create().json()["id"]
    do(application_id, "submit", "client")
    do(application_id, "approve", "manager", {"documents_complete": True})
    return application_id


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "broken"}


def test_create():
    response = create()
    assert response.status_code == 201
    assert response.json()["status"] == "draft"
    assert response.json()["number"].startswith("AO-")


def test_action_and_history():
    application_id = create().json()["id"]

    response = do(application_id, "submit", "client")
    assert response.status_code == 200
    assert response.json()["status"] == "on_review"

    history = client.get(f"{URL}/{application_id}/history").json()
    assert [item["action"] for item in history] == ["create", "submit"]
    assert history[0]["from_status"] is None


def test_action_not_allowed_in_state():
    application_id = create().json()["id"]

    response = do(application_id, "sign", "client")
    assert response.status_code == 409
    assert response.json()["error"] == "action_not_allowed"


def test_wrong_role():
    application_id = create().json()["id"]

    response = do(application_id, "submit", "manager")
    assert response.status_code == 403


def test_condition_failed():
    application_id = create().json()["id"]
    do(application_id, "submit", "client")

    response = do(application_id, "approve", "manager")
    assert response.status_code == 422
    assert response.json()["error"] == "condition_failed"


def test_full_path():
    application_id = create_in_checking()

    # Первая ветка не меняет статус, вторая меняет
    response = do(application_id, "compliance_check", "compliance", {"risk_level": "low"})
    assert response.json()["status"] == "checking"
    response = do(application_id, "backoffice_check", "back_office", {"requisites_ok": True})
    assert response.json()["status"] == "signing"

    do(application_id, "sign", "client")
    body = {"account_number": "40702810900000000001"}
    response = do(application_id, "open_account", "back_office", body)
    assert response.json()["status"] == "opened"


def test_high_risk_is_rejected():
    application_id = create_in_checking()

    do(application_id, "backoffice_check", "back_office", {"requisites_ok": True})
    response = do(application_id, "compliance_check", "compliance", {"risk_level": "high"})
    assert response.json()["status"] == "rejected"


def test_errors_and_list():
    response = client.get(f"{URL}/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"

    response = client.get(URL, params={"limit": 101})
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"

    create()
    response = client.get(URL, params={"status": ["draft", "opened"], "inn": "5401234567"})
    assert response.status_code == 200
    assert response.json()["total"] >= 1
