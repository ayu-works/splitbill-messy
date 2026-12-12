from fastapi import APIRouter

from app.db import get_group, insert_group
from app.models import group_payload

router = APIRouter()


def load_group(group_id):
    group = get_group(group_id)
    if group is None:
        raise LookupError("group")
    return group


def _validate_group(payload):
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name")
    people = payload.get("participants")
    if not isinstance(people, list) or not people:
        raise ValueError("participants")
    for person in people:
        if not isinstance(person, str) or not person.strip():
            raise ValueError("participant")
    if len(set(people)) != len(people):
        raise ValueError("participants: duplicate name")
    return name, people


@router.post("/groups", status_code=201)
def post_group(payload: dict):
    name, participants = _validate_group(payload)
    group_id = insert_group(name, participants)
    return group_payload(group_id, name, participants)


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    return load_group(group_id)
