def settlement(client, gid):
    response = client.get(f"/groups/{gid}/settlement")
    assert response.status_code == 200
    return response.json()["transfers"]


def test_spec_example(client, make_group, add_expense):
    gid = make_group(["Dev", "Rhea", "Asha"])
    add_expense(gid, "Asha", "100.00", ["Dev", "Rhea", "Asha"])
    assert settlement(client, gid) == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_omitted_participants_uses_group_order(client, make_group, add_expense):
    gid = make_group(["Asha", "Dev", "Rhea"])
    add_expense(gid, "Asha", "100.00")
    assert settlement(client, gid) == [
        {"from": "Dev", "to": "Asha", "amount": "33.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_paise_remainder_goes_to_first(client, make_group, add_expense):
    gid = make_group(["A", "B"])
    add_expense(gid, "B", "100.50", ["A", "B"])
    assert settlement(client, gid) == [{"from": "A", "to": "B", "amount": "50.50"}]


def test_self_only_expense(client, make_group, add_expense):
    gid = make_group(["A", "B"])
    add_expense(gid, "A", "40.00", ["A"])
    assert settlement(client, gid) == []


def test_no_expenses(client, make_group):
    assert settlement(client, make_group()) == []


def test_expenses_net_out(client, make_group, add_expense):
    gid = make_group(["A", "B"])
    add_expense(gid, "A", "50.00", ["A", "B"])
    add_expense(gid, "B", "50.00", ["A", "B"])
    assert settlement(client, gid) == []


def test_two_payers_one_creditor(client, make_group, add_expense):
    # A: +60 -10 = +50; B: -30 +20 = -10; C: -30 -10 = -40
    gid = make_group(["A", "B", "C"])
    add_expense(gid, "A", "90.00")
    add_expense(gid, "B", "30.00")
    transfers = settlement(client, gid)
    assert transfers == [
        {"from": "B", "to": "A", "amount": "10.00"},
        {"from": "C", "to": "A", "amount": "40.00"},
    ]


def test_multiple_creditors(client, make_group, add_expense):
    # A: +60, B: +20, C: -30, D: -50
    gid = make_group(["A", "B", "C", "D"])
    add_expense(gid, "A", "60.00", ["C", "D"])
    add_expense(gid, "B", "20.00", ["D"])
    transfers = settlement(client, gid)
    assert transfers == [
        {"from": "C", "to": "A", "amount": "30.00"},
        {"from": "D", "to": "A", "amount": "30.00"},
        {"from": "D", "to": "B", "amount": "20.00"},
    ]
    total_paid = sum(float(t["amount"]) for t in transfers)
    assert round(total_paid, 2) == 80.00


def test_settlement_missing_group(client):
    assert client.get("/groups/999999/settlement").status_code == 404


def test_summary_settled(client, make_group):
    gid = make_group(name="Trip")
    response = client.get(f"/groups/{gid}/summary")
    assert response.status_code == 200
    assert response.json() == {"summary": "Trip is settled"}


def test_summary_unsettled_default_currency(client, make_group, add_expense):
    gid = make_group(["Dev", "Rhea", "Asha"], name="Trip")
    add_expense(gid, "Asha", "100.00")
    assert client.get(f"/groups/{gid}/summary").json() == {
        "summary": "Trip | Dev pays Asha Rs 34.00 | Rhea pays Asha Rs 33.00"
    }


def test_summary_custom_currency(client, make_group, add_expense, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    gid = make_group(["Dev", "Asha"], name="Trip")
    add_expense(gid, "Asha", "10.00")
    assert client.get(f"/groups/{gid}/summary").json() == {
        "summary": "Trip | Dev pays Asha INR 5.00"
    }


def test_summary_missing_group(client):
    assert client.get("/groups/999999/summary").status_code == 404
