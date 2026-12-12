import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    return TestClient(create_app())


@pytest.fixture
def make_group(client):
    def _make(participants=("Dev", "Rhea", "Asha"), name="Trip"):
        response = client.post("/groups", json={"name": name, "participants": list(participants)})
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return _make


@pytest.fixture
def add_expense(client):
    def _add(group_id, payer, amount, participants=None, description="x"):
        body = {"payer": payer, "amount": amount, "description": description}
        if participants is not None:
            body["participants"] = participants
        response = client.post(f"/groups/{group_id}/expenses", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return _add
