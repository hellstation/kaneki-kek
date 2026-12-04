from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import phonenumbers
from phonenumbers import carrier, geocoder, timezone


async def run_phone(raw: str) -> AsyncIterator[dict[str, Any]]:
    yield {"event": "module", "id": "parse", "title": "Number parse", "status": "running", "count": 0}
    parsed = None
    error = None
    try:
        parsed = phonenumbers.parse(raw, None)
    except phonenumbers.NumberParseException:
        try:
            parsed = phonenumbers.parse(raw, "RU")
        except phonenumbers.NumberParseException as exc:
            error = str(exc)

    if parsed is None:
        yield {
            "event": "module",
            "id": "parse",
            "title": "Number parse",
            "status": "error",
            "count": 0,
            "data": {"error": error or "Could not parse the number"},
        }
        return

    valid = phonenumbers.is_valid_number(parsed)
    possible = phonenumbers.is_possible_number(parsed)
    region = phonenumbers.region_code_for_number(parsed)
    data = {
        "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
        "international": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        "national": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
        "country_code": parsed.country_code,
        "region": region,
        "valid": valid,
        "possible": possible,
        "type": str(phonenumbers.number_type(parsed)),
        "location": geocoder.description_for_number(parsed, "en"),
        "carrier": carrier.name_for_number(parsed, "en"),
        "timezones": list(timezone.time_zones_for_number(parsed)),
    }
    yield {
        "event": "module",
        "id": "parse",
        "title": "Number parse",
        "status": "done" if valid else "empty",
        "count": len([v for v in data.values() if v]),
        "data": data,
    }
