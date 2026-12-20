"""Refuse comments that contain contact details (COMPLIANCE: DIS-04).

Comments are published at once, so a name or comment that contains an email
address, a phone number or a Saudi ID number could expose someone's contact
details. Text is normalised first, so Arabic digits, full-width characters and
invisible characters cannot be used to slip past the patterns.

Known limits, on purpose, to avoid refusing ordinary numbers:
- International numbers are caught only when written with + or 00.
- A Saudi mobile is caught as 05XXXXXXXX or with the 966 code, not as a bare
  nine-digit 5XXXXXXXX, which looks the same as an amount.
- ID numbers are caught only as ten digits written together.
- Spelled-out contacts ("name at gmail dot com") are not caught.
"""
import re
import unicodedata

CONTACT_DETAILS_MESSAGE = (
    "Please remove email addresses, phone numbers and ID numbers before posting."
)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

_SEP = r"[ .-]?"
# 05XXXXXXXX, 9665XXXXXXXX, +9665XXXXXXXX, 009665XXXXXXXX, with optional single separators.
_SAUDI_MOBILE = re.compile(
    rf"(?<![\d+])(?:(?:\+|00){_SEP}966{_SEP}|966{_SEP}|0)5\d(?:{_SEP}\d){{7}}(?!\d)"
)
# + or 00, then 7 to 15 digits with separators, spaces or brackets between them.
_INTERNATIONAL = re.compile(r"(?<![\w+])(?:\+|00)\d(?:[ .()-]{0,2}\d){6,14}(?!\d)")
# Saudi national ID or iqama: ten digits starting with 1 or 2.
_SAUDI_ID = re.compile(r"(?<![\d.,])[12]\d{9}(?![\d,]|\.\d)")


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    out = []
    for ch in text:
        if unicodedata.category(ch) == "Cf":        # zero-width and direction marks
            continue
        if ch.isdecimal():                          # Arabic-Indic and other digits
            out.append(str(unicodedata.decimal(ch)))
        else:
            out.append(ch)
    return "".join(out)


def contains_contact_details(text: str) -> bool:
    normalised = _normalise(text)
    return any(
        pattern.search(normalised)
        for pattern in (_EMAIL, _SAUDI_MOBILE, _INTERNATIONAL, _SAUDI_ID)
    )
