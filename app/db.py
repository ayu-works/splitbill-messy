import sqlite3
from contextlib import closing

from app import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT
);
CREATE TABLE IF NOT EXISTS members (
    group_id INTEGER,
    name TEXT,
    position INTEGER
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER,
    payer TEXT,
    amount TEXT,
    description TEXT
);
CREATE TABLE IF NOT EXISTS expense_shares (
    expense_id INTEGER,
    name TEXT,
    position INTEGER
);
"""


def get_conn():
    conn = sqlite3.connect(config.database_path())
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def insert_group(name, participants):
    with closing(get_conn()) as conn, conn:
        group_id = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,)).lastrowid
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            [(group_id, person, index) for index, person in enumerate(participants)],
        )
    return group_id


def get_group(group_id):
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position", (group_id,)
        ).fetchall()
    return {"id": row["id"], "name": row["name"], "participants": [m["name"] for m in members]}


def insert_expense(group_id, payer, amount, description, participants):
    with closing(get_conn()) as conn, conn:
        expense_id = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        ).lastrowid
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            [(expense_id, person, index) for index, person in enumerate(participants)],
        )
    return expense_id


def _shares(conn, expense_id):
    rows = conn.execute(
        "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position", (expense_id,)
    ).fetchall()
    return [row["name"] for row in rows]


def list_expenses(group_id):
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT id, payer, amount, description FROM expenses WHERE group_id = ? ORDER BY id",
            (group_id,),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "payer": row["payer"],
                "amount": row["amount"],
                "description": row["description"],
                "participants": _shares(conn, row["id"]),
            }
            for row in rows
        ]
