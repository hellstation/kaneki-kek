from __future__ import annotations

import asyncio
import hashlib
import re
import uuid
from collections.abc import AsyncIterator
from typing import Any

from email_validator import EmailNotValidError, validate_email

from app.osint.domain import dns_records, rdap_whois
from app.osint.http import client

GMAIL_DOMAINS = {"gmail.com", "googlemail.com"}
YAHOO_DOMAINS = {"yahoo.com", "yahoo.co.uk", "ymail.com", "rocketmail.com"}
OUTLOOK_DOMAINS = {"outlook.com", "hotmail.com", "live.com", "msn.com"}
DISPOSABLE = {
    "mailinator.com", "guerrillamail.com", "guerrillamail.net", "10minutemail.com",
    "tempmail.com", "temp-mail.org", "yopmail.com", "trashmail.com", "getnada.com",
    "sharklasers.com", "discard.email", "mailnesia.com", "maildrop.cc",
}

MISSING_RE = re.compile(
    r"5\.1\.1|5\.1\.10|no such user|user unknown|mailbox unavailable|does not exist|"
    r"recipient rejected|unknown user|invalid recipient|not found",
    re.I,
)
BANNED_RE = re.compile(
    r"disabled|deactivated|banned|blocked|suspended|rejected.*policy|"
    r"5\.7\.1|5\.2\.1|account is disabled|mailbox disabled|not allowed",
    re.I,
)


def _syntax_valid(email: str) -> tuple[bool, str | None]:
    try:
        validate_email(email, check_deliverability=False)
        return True, None
    except EmailNotValidError as exc:
        return False, str(exc)


def _provider_rules(local: str, domain: str) -> str | None:
    host = domain.lower().rstrip(".")
    base = local.split("+", 1)[0]
    if host in GMAIL_DOMAINS:
        letters = re.sub(r"\.", "", base)
        if not re.fullmatch(r"[a-z0-9.]+", base, flags=re.I):
            return "Gmail allows only letters, numbers, and dots"
        if base.startswith(".") or base.endswith(".") or ".." in base:
            return "Invalid dots in the Gmail address"
        if len(letters) < 6 or len(letters) > 30:
            return "Gmail local part must be 6 to 30 characters"
    if host in YAHOO_DOMAINS and len(base) < 4:
        return "Yahoo local part is too short"
    return None


def _mx_hosts(items: list[str]) -> list[str]:
    hosts: list[str] = []
    for item in items:
        host = item.strip().rstrip(".").split()[-1]
        if host and host not in hosts:
            hosts.append(host)
    return hosts


def _classify_reply(code: int, reply: str) -> str:
    text = reply or ""
    if BANNED_RE.search(text) or code in {521, 554} and BANNED_RE.search(text):
        return "banned"
    if code in {550, 551, 552, 553, 511} or MISSING_RE.search(text) or 500 <= code < 600:
        if BANNED_RE.search(text):
            return "banned"
        return "reject"
    if code in {250, 251}:
        return "accept"
    return "unknown"


async def _read_reply(reader: asyncio.StreamReader) -> tuple[int, str]:
    lines: list[str] = []
    while True:
        raw = await asyncio.wait_for(reader.readline(), 10)
        if not raw:
            break
        line = raw.decode("utf-8", "replace").rstrip()
        lines.append(line)
        if len(line) >= 4 and line[3] == " ":
            break
    text = "\n".join(lines)
    code = int(lines[0][:3]) if lines and lines[0][:3].isdigit() else 0
    return code, text


async def _smtp_session(host: str, addresses: list[str]) -> dict[str, Any]:
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, 25), 10)

    async def send(cmd: str | None = None) -> tuple[int, str]:
        if cmd is not None:
            writer.write(f"{cmd}\r\n".encode("ascii", "replace"))
            await writer.drain()
        return await _read_reply(reader)

    results: dict[str, tuple[int, str]] = {}
    try:
        code, banner = await send()
        if code != 220:
            return {"ok": False, "error": banner or f"SMTP {code}", "mx": host, "results": {}}
        await send("HELO kaneki-recon.local")
        await send("MAIL FROM:<>")
        for addr in addresses:
            code, reply = await send(f"RCPT TO:<{addr}>")
            results[addr] = (code, reply)
            await send("RSET")
            await send("MAIL FROM:<>")
        await send("QUIT")
        return {"ok": True, "mx": host, "results": results, "error": None}
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


async def _smtp_verify(email: str, domain: str, mx_hosts: list[str]) -> dict[str, Any]:
    probe = f"kaneki-nx-{uuid.uuid4().hex[:10]}@{domain}"
    last_error = "MX hosts unavailable"
    for host in mx_hosts[:3]:
        try:
            session = await _smtp_session(host, [email, probe])
        except Exception as exc:
            last_error = str(exc)
            continue
        if not session.get("ok"):
            last_error = str(session.get("error") or last_error)
            continue
        real = session["results"].get(email, (0, ""))
        fake = session["results"].get(probe, (0, ""))
        real_kind = _classify_reply(real[0], real[1])
        fake_kind = _classify_reply(fake[0], fake[1])
        catch_all = real_kind == "accept" and fake_kind == "accept"
        return {
            "status": "catch-all" if catch_all else real_kind,
            "code": real[0],
            "reply": real[1],
            "mx": host,
            "catch_all": catch_all,
            "probe_status": fake_kind,
        }
    return {
        "status": "unknown",
        "code": None,
        "reply": last_error,
        "mx": None,
        "catch_all": False,
        "probe_status": "unknown",
    }


async def run_email(email: str) -> AsyncIterator[dict[str, Any]]:
    local, _, domain = email.partition("@")
    host = domain.lower().rstrip(".")
    format_ok, format_error = _syntax_valid(email)
    provider_error = _provider_rules(local, domain) if format_ok else None
    disposable = host in DISPOSABLE

    yield {"event": "module", "id": "identity", "title": "Identity", "status": "running", "count": 0}
    yield {"event": "module", "id": "mx", "title": "MX Records", "status": "running", "count": 0}

    records = await dns_records(domain) if domain else {}
    mx = records.get("MX", []) if records else []
    mx_ok = bool(mx)

    smtp: dict[str, Any] = {"status": "skipped", "catch_all": False}
    if format_ok and mx_ok:
        yield {
            "event": "module",
            "id": "identity",
            "title": "Identity",
            "status": "running",
            "count": 0,
            "data": {"email": email},
        }
        smtp = await _smtp_verify(email, host, _mx_hosts(mx))

    mailbox = smtp.get("status")
    if not format_ok:
        valid, validity, reason = False, "Invalid", format_error or "Invalid email format"
    elif provider_error:
        valid, validity, reason = False, "Invalid", provider_error
    elif not mx_ok:
        valid, validity, reason = False, "Invalid", "Domain has no MX records — mail is not accepted"
    elif mailbox == "banned":
        valid, validity, reason = False, "Invalid", "Mailbox is blocked, disabled, or rejected by policy"
    elif mailbox == "reject":
        valid, validity, reason = False, "Invalid", "SMTP: mailbox does not exist"
    elif mailbox == "catch-all":
        valid, validity, reason = False, "Unconfirmed", "Domain accepts any address (catch-all); mailbox existence cannot be proven"
    elif mailbox == "accept" and disposable:
        valid, validity, reason = False, "Invalid", "Disposable email domain"
    elif mailbox == "accept":
        valid, validity, reason = True, "Valid", "SMTP accepted the recipient and rejected a probe address — mailbox exists"
    else:
        valid, validity, reason = False, "Unconfirmed", smtp.get("reply") or "SMTP did not confirm mailbox existence"

    yield {
        "event": "module",
        "id": "identity",
        "title": "Identity",
        "status": "done",
        "count": 3,
        "data": {
            "email": email,
            "local_part": local,
            "domain": domain,
            "format_valid": format_ok,
            "mx_valid": mx_ok,
            "disposable": disposable,
            "mailbox": mailbox,
            "smtp_code": smtp.get("code"),
            "smtp_mx": smtp.get("mx"),
            "catch_all": smtp.get("catch_all"),
            "valid": valid,
            "validity": validity,
            "reason": reason,
        },
    }

    yield {
        "event": "module",
        "id": "mx",
        "title": "MX Records",
        "status": "done" if mx else "empty",
        "count": len(mx),
        "data": {
            "items": mx,
            "spf": [t for t in records.get("TXT", []) if "spf" in t.lower()],
            "dmarc": records.get("TXT", []),
        },
    }

    yield {"event": "module", "id": "whois", "title": "Email domain WHOIS", "status": "running", "count": 0}
    whois_data = await rdap_whois(domain) if domain else {"error": "No domain"}
    yield {
        "event": "module",
        "id": "whois",
        "title": "Email domain WHOIS",
        "status": "done",
        "count": 1,
        "data": whois_data,
    }

    digest = hashlib.md5(email.strip().lower().encode("utf-8")).hexdigest()
    gravatar_url = f"https://www.gravatar.com/avatar/{digest}?d=404"
    exists = False
    try:
        async with client() as http:
            resp = await http.get(gravatar_url)
            exists = resp.status_code == 200
    except Exception:
        exists = False
    yield {
        "event": "module",
        "id": "gravatar",
        "title": "Gravatar",
        "status": "done" if exists else "empty",
        "count": 1 if exists else 0,
        "data": {"hash": digest, "url": gravatar_url if exists else None, "found": exists},
    }
