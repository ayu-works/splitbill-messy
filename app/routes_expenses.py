from fastapi import APIRouter

from app.currency_utils import format_paise, parse_amount
from app.db import insert_expense, list_expenses
from app.models import expense_payload
from app.notifications import format_summary
from app.routes_groups import load_group
from app.settlement_engine import settle

router = APIRouter()


def _payer(payload, members):
    payer = payload.get("payer")
    if not isinstance(payer, str) or payer not in members:
        raise ValueError("payer")
    return payer


def _description(payload):
    description = payload.get("description", "")
    if not isinstance(description, str):
        raise ValueError("description")
    return description


def _participants(payload, members):
    chosen = payload.get("participants")
    if chosen is None:
        return list(members)
    if not isinstance(chosen, list) or not chosen:
        raise ValueError("participants")
    for person in chosen:
        if not isinstance(person, str) or person not in members:
            raise ValueError("participant")
    if len(set(chosen)) != len(chosen):
        raise ValueError("participants: duplicate name")
    return chosen


@router.post("/groups/{group_id}/expenses", status_code=201)
def post_expense(group_id: int, payload: dict):
    members = load_group(group_id)["participants"]
    payer = _payer(payload, members)
    amount = format_paise(parse_amount(payload.get("amount")))
    description = _description(payload)
    participants = _participants(payload, members)
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return expense_payload(expense_id, payer, amount, description, participants)


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = load_group(group_id)
    return {"transfers": settle(list_expenses(group_id), group["participants"])}


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = load_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return {"summary": format_summary(group["name"], transfers)}
