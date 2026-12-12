from app.currency_utils import format_paise, parse_amount
from app.models import transfer_payload


def split_shares(total_paise: int, participants: list[str]) -> dict[str, int]:
    """Split whole rupees equally; leftover rupees go to earlier names, paise to the first."""
    rupees, remainder = divmod(total_paise, 100)
    base, left = divmod(rupees, len(participants))
    return {
        person: base * 100 + (100 if index < left else 0) + (remainder if index == 0 else 0)
        for index, person in enumerate(participants)
    }


def balances_for(expenses, members):
    balances = dict.fromkeys(members, 0)
    for expense in expenses:
        total = parse_amount(expense["amount"])
        balances[expense["payer"]] += total
        shares = split_shares(total, expense["participants"] or list(members))
        for person, share in shares.items():
            balances[person] -= share
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [[name, -amount] for name, amount in balances.items() if amount < 0]
    creditors = [[name, amount] for name, amount in balances.items() if amount > 0]
    transfers = []
    while debtors and creditors:
        debtor, creditor = debtors[0], creditors[0]
        paid = min(debtor[1], creditor[1])
        transfers.append(transfer_payload(debtor[0], creditor[0], format_paise(paid)))
        debtor[1] -= paid
        creditor[1] -= paid
        if debtor[1] == 0:
            debtors.pop(0)
        if creditor[1] == 0:
            creditors.pop(0)
    return transfers
