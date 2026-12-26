"""Detecting contact details in comments (COMPLIANCE: DIS-04).

All numbers and addresses are synthetic.
"""
import pytest

from app.core.contact_filter import contains_contact_details

REJECTED = [
    # email addresses
    "write to fake.person@example.com",
    "FAKE.PERSON+tag@Example.co.uk",
    "name@sub.example.sa",
    "fake.person＠example.com",                 # full-width @
    # Saudi mobile numbers
    "0551234567",
    "call 055 123 4567",
    "055-123-4567",
    "055.123.4567",
    "+966551234567",
    "+966 55 123 4567",
    "00966551234567",
    "966551234567",
    "٠٥٥١٢٣٤٥٦٧",                                 # Arabic-Indic digits
    "۰۵۵۱۲۳۴۵۶۷",                                 # Eastern Arabic-Indic digits
    "رقمي 0551234567 للتواصل",
    "0551\u200b234567",                           # zero-width space inside
    # international numbers written with + or 00
    "+1 415 555 0100",
    "+44 20 7946 0958",
    "+20 100 123 4567",
    "+971-50-123-4567",
    "0044 20 7946 0958",
    "+1 (415) 555-0100",
    # Saudi national ID / iqama: 10 digits starting with 1 or 2
    "1012345678",
    "2123456789",
    "هويتي ١٠١٢٣٤٥٦٧٨",
    "ID:1012345678.",
]

ALLOWED = [
    "Great tool!",
    "",
    "I used it in 2026",
    "from 2020 to 2026",
    "costs 1500 SAR",
    "price: 1,500,000 riyals",
    "1,234,567,890 visits",
    "1.5 seconds faster",
    "score went from 45 to 92",
    "page speed 3200ms",
    "top 10 tips, 100% useful",
    "500000000",                                  # nine digits starting with 5
    "123456789",                                  # nine digits
    "12345678901",                                # eleven digits
    "3012345678",                                 # ten digits not starting with 1 or 2
    "+20%",
    "+5 points",
    "version 1.2.3.4",
    "call me at the office",
    "@jane great point",                          # a mention, not an email
    "email me",
    "٢٠٢٦ سنة ممتازة",
    "Windows 10 and 11",
    "Date 2026-12-20",
]


@pytest.mark.parametrize("text", REJECTED)
def test_contact_details_are_detected(text):
    assert contains_contact_details(text)


@pytest.mark.parametrize("text", ALLOWED)
def test_ordinary_text_and_numbers_are_allowed(text):
    assert not contains_contact_details(text)
