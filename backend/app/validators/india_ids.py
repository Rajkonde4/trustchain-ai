import re

_MULT_TABLE = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)

_PERM_TABLE = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)

_INV_TABLE = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)

PAN_ENTITY_CODES = frozenset({"P", "C", "H", "F", "A", "T", "B", "L", "J", "G"})
_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def _digits_only(value: str | None) -> str:
    if not value:
        return ""
    return "".join(ch for ch in str(value) if ch.isdigit())


def verhoeff_valid(digits: str) -> bool:
    cleaned = _digits_only(digits)
    if not cleaned:
        return False
    c = 0
    for idx, ch in enumerate(reversed(cleaned)):
        c = _MULT_TABLE[c][_PERM_TABLE[idx % 8][int(ch)]]
    return c == 0


def verhoeff_check_digit(digits: str) -> str:
    cleaned = _digits_only(digits)
    if not cleaned:
        raise ValueError("Digits are required to compute Verhoeff check digit")
    c = 0
    for idx, ch in enumerate(reversed(cleaned)):
        c = _MULT_TABLE[c][_PERM_TABLE[(idx + 1) % 8][int(ch)]]
    return str(_INV_TABLE[c])


def is_valid_pan(value: str | None) -> bool:
    if not value:
        return False
    normalized = str(value).strip().upper()
    if not _PAN_RE.match(normalized):
        return False
    return normalized[3] in PAN_ENTITY_CODES


def is_valid_aadhaar(value: str | None) -> bool:
    digits = _digits_only(value)
    if len(digits) != 12 or digits[0] not in "23456789":
        return False
    return verhoeff_valid(digits)