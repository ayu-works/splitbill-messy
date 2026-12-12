import pytest


def test_create_group(client):
    body = {"name": "Friday dinner", "participants": ["Dev", "Rhea"]}
    response = client.post("/groups", json=body)
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Friday dinner"
    assert body["participants"] == ["Dev", "Rhea"]
    assert "id" in body


def test_get_group_round_trips_names(client):
    created = client.post(
        "/groups", json={"name": "O'Brien's party", "participants": ["O'Brien", "Asha"]}
    ).json()
    response = client.get(f"/groups/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created
    assert response.json()["participants"] == ["O'Brien", "Asha"]


def test_groups_get_distinct_ids(make_group):
    assert make_group() != make_group()


def test_get_missing_group(client):
    response = client.get("/groups/999999")
    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "participants": ["A"]},
        {"name": "   ", "participants": ["A"]},
        {"name": 5, "participants": ["A"]},
        {"name": None, "participants": ["A"]},
        {"participants": ["A"]},
        {"name": "Trip"},
        {"name": "Trip", "participants": "A"},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": ["A", ""]},
        {"name": "Trip", "participants": ["A", "  "]},
        {"name": "Trip", "participants": ["A", 3]},
        {"name": "Trip", "participants": ["A", "A"]},
        ["Trip", ["A"]],
    ],
)
def test_create_group_rejects_bad_input(client, body):
    response = client.post("/groups", json=body)
    assert response.status_code == 422
    assert "detail" in response.json()
