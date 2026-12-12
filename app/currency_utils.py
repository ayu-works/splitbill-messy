import re
from decimal import Decimal

_AMOUNT = re.compile(r"[0-9]+(\.[0-9]{1,2})?")


def parse_amount(value) -> int:
    """Turn a rupee string such as "100.00" into whole paise."""
    if not isinstance(value, str) or not _AMOUNT.fullmatch(value.strip()):
        raise ValueError("amount")
    paise = int(Decimal(value.strip()) * 100)
    if paise <= 0:
        raise ValueError("amount")
    return paise


def format_paise(paise: int) -> str:
    return f"{paise // 100}.{paise % 100:02d}"
