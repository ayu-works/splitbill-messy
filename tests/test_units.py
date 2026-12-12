import pytest

from app import config
from app.currency_utils import format_paise, parse_amount
from app.models import expense_payload, group_payload, transfer_payload
from app.notifications import format_summary
from app.settlement_engine import balances_for, settle, split_shares


def test_config_defaults(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert config.database_path() == "splitbill.db"
    assert config.currency_label() == "Rs"


def test_config_env_overrides(monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", "/tmp/other.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    assert config.database_path() == "/tmp/other.db"
    assert config.currency_label() == "INR"


@pytest.mark.parametrize(
    "value, expected",
    [("100.00", 10000), ("100", 10000), ("100.5", 10050), (" 7.25 ", 725), ("0.01", 1)],
)
def test_parse_amount_valid(value, expected):
    assert parse_amount(value) == expected


@pytest.mark.parametrize(
    "value",
    [10, 10.5, None, True, "10.999", "abc", "Rs 10", "-5.00", "0.00", "0", "", "1.", ".5"],
)
def test_parse_amount_invalid(value):
    with pytest.raises(ValueError):
        parse_amount(value)


@pytest.mark.parametrize("paise, text", [(3400, "34.00"), (5, "0.05"), (10050, "100.50")])
def test_format_paise(paise, text):
    assert format_paise(paise) == text


def test_payload_builders():
    assert group_payload(1, "Trip", ["A", "B"]) == {
        "id": 1,
        "name": "Trip",
        "participants": ["A", "B"],
    }
    assert expense_payload(2, "A", "10.00", "cab", ["A"]) == {
        "id": 2,
        "payer": "A",
        "amount": "10.00",
        "description": "cab",
        "participants": ["A"],
    }
    assert transfer_payload("B", "A", "5.00") == {"from": "B", "to": "A", "amount": "5.00"}


@pytest.mark.parametrize(
    "total, people, expected",
    [
        (10000, ["Dev", "Rhea", "Asha"], {"Dev": 3400, "Rhea": 3300, "Asha": 3300}),
        (10050, ["A", "B"], {"A": 5050, "B": 5000}),
        (10000, ["A"], {"A": 10000}),
        (500, ["A", "B", "C"], {"A": 200, "B": 200, "C": 100}),
        (99, ["A", "B"], {"A": 99, "B": 0}),
        (20075, ["A", "B", "C", "D"], {"A": 5075, "B": 5000, "C": 5000, "D": 5000}),
    ],
)
def test_split_shares(total, people, expected):
    shares = split_shares(total, people)
    assert shares == expected
    assert sum(shares.values()) == total


def test_balances_for_empty_participants_means_all_members():
    expenses = [{"payer": "A", "amount": "100.00", "participants": []}]
    assert balances_for(expenses, ["A", "B"]) == {"A": 5000, "B": -5000}


def test_balances_for_explicit_participants():
    expenses = [{"payer": "A", "amount": "30.00", "participants": ["C"]}]
    assert balances_for(expenses, ["A", "B", "C"]) == {"A": 3000, "B": 0, "C": -3000}


def test_settle_greedy_member_order():
    expenses = [
        {"payer": "A", "amount": "60.00", "participants": ["C", "D"]},
        {"payer": "B", "amount": "20.00", "participants": ["D"]},
    ]
    assert settle(expenses, ["A", "B", "C", "D"]) == [
        {"from": "C", "to": "A", "amount": "30.00"},
        {"from": "D", "to": "A", "amount": "30.00"},
        {"from": "D", "to": "B", "amount": "20.00"},
    ]


def test_settle_no_expenses():
    assert settle([], ["A", "B"]) == []


def test_format_summary_settled():
    assert format_summary("Trip", []) == "Trip is settled"


def test_format_summary_default_currency(monkeypatch):
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    transfers = [{"from": "Dev", "to": "Asha", "amount": "34.00"}]
    assert format_summary("Trip", transfers) == "Trip | Dev pays Asha Rs 34.00"


def test_format_summary_custom_currency(monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    transfers = [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]
    assert format_summary("Trip", transfers) == (
        "Trip | Dev pays Asha INR 34.00 | Rhea pays Asha INR 33.00"
    )
