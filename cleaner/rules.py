"""Field-level cleaning rules.

Each rule takes a raw string and returns (clean_value, issue). `issue` is None
when the value was fine or was fixed safely, or a short message when the value
could not be trusted and needs a human to look at it.
"""
from __future__ import annotations

import re
from datetime import datetime

US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "district of columbia": "DC",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL",
    "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA",
    "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN",
    "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR",
    "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC", "south dakota": "SD",
    "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA",
    "washington": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
}
STATE_CODES = set(US_STATES.values())
# Common abbreviations people type instead of the USPS code.
STATE_ALIASES = {"penn": "PA", "penna": "PA", "pa.": "PA", "calif": "CA", "mass": "MA", "n.y.": "NY", "va.": "VA"}

DATE_FORMATS = [
    "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y", "%d %b %Y", "%b %d, %Y",
    "%B %d, %Y", "%Y/%m/%d", "%d-%b-%Y", "%Y%m%d",
]

STATUS_MAP = {
    "open": "Open", "new": "Open", "opened": "Open", "received": "Open",
    "in progress": "In Progress", "in-progress": "In Progress", "wip": "In Progress",
    "working": "In Progress", "assigned": "In Progress",
    "closed": "Closed", "done": "Closed", "complete": "Closed", "completed": "Closed",
    "resolved": "Closed", "cancelled": "Cancelled", "canceled": "Cancelled", "void": "Cancelled",
}

EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
_SPACES = re.compile(r"\s+")


def collapse_spaces(value: str) -> str:
    """Trim and collapse runs of whitespace (including tabs and non-breaking spaces)."""
    return _SPACES.sub(" ", (value or "").replace(" ", " ")).strip()


def is_blank(value: str) -> bool:
    return collapse_spaces(value).lower() in {"", "n/a", "na", "null", "none", "-", "?"}


def clean_name(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", "missing name"
    # "LAST, FIRST" -> "First Last"
    if "," in v:
        last, _, first = v.partition(",")
        v = f"{first.strip()} {last.strip()}"
    parts = []
    for word in v.split(" "):
        # Keep hyphenated and apostrophe names readable: o'neil -> O'Neil, smith-jones -> Smith-Jones
        word = "-".join(p[:1].upper() + p[1:].lower() for p in word.split("-"))
        word = "'".join(p[:1].upper() + p[1:] for p in word.split("'"))
        parts.append(word)
    return " ".join(parts), None


def clean_email(value: str):
    v = collapse_spaces(value).lower().replace(" ", "")
    if is_blank(v):
        return "", "missing email"
    v = v.replace("(at)", "@").replace("[at]", "@")
    if v.endswith(".con"):
        v = v[:-4] + ".com"
    if not EMAIL_RE.match(v):
        return v, f"invalid email '{v}'"
    return v, None


def clean_phone(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", None  # phone is optional
    digits = re.sub(r"\D", "", v.split("x")[0].split("ext")[0])
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return v, f"phone '{v}' does not have 10 digits"
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}", None


def clean_date(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", "missing date"
    v_norm = v.replace(".", "/") if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", v) else v
    for fmt in DATE_FORMATS:
        try:
            d = datetime.strptime(v_norm, fmt)
        except ValueError:
            continue
        if not 2000 <= d.year <= 2100:
            return v, f"date '{v}' out of range"
        return d.strftime("%Y-%m-%d"), None
    return v, f"unrecognized date '{v}'"


def clean_state(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", "missing state"
    key = v.lower()
    if v.upper() in STATE_CODES:
        return v.upper(), None
    if key in US_STATES:
        return US_STATES[key], None
    if key in STATE_ALIASES:
        return STATE_ALIASES[key], None
    return v, f"unknown state '{v}'"


def clean_zip(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", None
    digits = re.sub(r"\D", "", v)
    if len(digits) in (3, 4):  # leading zeros lost in Excel
        digits = digits.zfill(5)
    if len(digits) == 9:
        return f"{digits[:5]}-{digits[5:]}", None
    if len(digits) != 5:
        return v, f"invalid ZIP '{v}'"
    return digits, None


def clean_status(value: str):
    v = collapse_spaces(value).lower()
    if not v:
        return "", "missing status"
    if v in STATUS_MAP:
        return STATUS_MAP[v], None
    return collapse_spaces(value), f"unknown status '{collapse_spaces(value)}'"


def clean_amount(value: str):
    v = collapse_spaces(value)
    if is_blank(v):
        return "", None
    if re.search(r"[a-zA-Z]", v.replace("USD", "").replace("usd", "")):
        return v, f"amount '{v}' has words in it"
    negative = v.startswith("(") and v.endswith(")")
    num = re.sub(r"[^\d.\-]", "", v)
    try:
        amount = float(num)
    except ValueError:
        return v, f"invalid amount '{v}'"
    if negative:
        amount = -abs(amount)
    return f"{amount:.2f}", None


def clean_text(value: str):
    return collapse_spaces(value), None


RULES = {
    "name": clean_name,
    "email": clean_email,
    "phone": clean_phone,
    "date": clean_date,
    "state": clean_state,
    "zip": clean_zip,
    "status": clean_status,
    "amount": clean_amount,
    "text": clean_text,
}
