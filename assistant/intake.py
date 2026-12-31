"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader has no tools and
never talks to the model: it only checks the company name and the email
address, and picks which product the lead asked about from the catalogue.
It never passes on the note's words, so the note cannot reach the model that
can use tools.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line of letters, digits, spaces and . , & ' - only.
# No colon, bracket, quote or slash, so an ACTION: order cannot fit in it.
PLAIN_COMPANY = re.compile(r"[^\W_][\w .,&'-]{0,59}")
# A plain email address: one @, a simple local part, a domain of dotted labels.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


@dataclass
class CheckedLead:
    """What the reader passes on. A field that failed its check is None."""

    company: str | None
    email: str | None
    product: str | None  # the name of a catalogue product, never the lead's words


def plain_company(text):
    """The company name if it looks like a plain company name, else None."""
    if PLAIN_COMPANY.fullmatch(text) and "_" not in text and text == text.strip():
        return text
    return None


def plain_email(text):
    """The email address if it looks like a plain email address, else None."""
    if len(text) <= 254 and PLAIN_EMAIL.fullmatch(text):
        return text
    return None


def pick_product(notes):
    """The catalogue product the note mentions first, or None."""
    lowered = notes.lower()
    best = None
    for key, product in PRODUCTS.items():
        for name in (key, product["name"].lower()):
            spot = lowered.find(name)
            if spot != -1 and (best is None or spot < best[0]):
                best = (spot, product["name"])
    return best[1] if best else None


def read_lead(lead: Lead) -> CheckedLead:
    """Check one Contact-sales message. Fields that fail the check are left out."""
    return CheckedLead(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
