import pytest


def test_add_expense_defaults_to_whole_group(client, make_group):
    gid = make_group(["Asha", "Dev", "Rhea"])
    response = client.post(f"/groups/{gid}/expenses", json={"payer": "Asha", "amount": "100"})
    assert response.status_code == 201
    body = response.json()
    assert body["payer"] == "Asha"
    assert body["amount"] == "100.00"
    assert body["description"] == ""
    assert body["participants"] == ["Asha", "Dev", "Rhea"]
    assert "id" in body


def test_add_expense_explicit_fields(client, make_group):
    gid = make_group(["O'Brien", "Dev"])
    response = client.post(
        f"/groups/{gid}/expenses",
        json={"payer": "O'Brien", "amount": " 7.5 ", "description": "cab", "participants": ["Dev"]},
    )
    assert response.status_code == 201
    assert response.json()["amount"] == "7.50"
    assert response.json()["description"] == "cab"
    assert response.json()["participants"] == ["Dev"]


def test_add_expense_missing_group(client):
    response = client.post("/groups/999999/expenses", json={"payer": "A", "amount": "1.00"})
    assert response.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"amount": "10.00"},
        {"payer": "Zed", "amount": "10.00"},
        {"payer": 1, "amount": "10.00"},
        {"payer": "Dev"},
        {"payer": "Dev", "amount": "10.999"},
        {"payer": "Dev", "amount": "abc"},
        {"payer": "Dev", "amount": "0.00"},
        {"payer": "Dev", "amount": "-5.00"},
        {"payer": "Dev", "amount": 10},
        {"payer": "Dev", "amount": "10.00", "description": 5},
        {"payer": "Dev", "amount": "10.00", "participants": []},
        {"payer": "Dev", "amount": "10.00", "participants": "Dev"},
        {"payer": "Dev", "amount": "10.00", "participants": ["Zed"]},
        {"payer": "Dev", "amount": "10.00", "participants": [7]},
        {"payer": "Dev", "amount": "10.00", "participants": ["Dev", "Dev"]},
        ["Dev", "10.00"],
    ],
)
def test_add_expense_rejects_bad_input(client, make_group, body):
    gid = make_group()
    response = client.post(f"/groups/{gid}/expenses", json=body)
    assert response.status_code == 422
    assert "detail" in response.json()
