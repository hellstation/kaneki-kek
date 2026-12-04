import ipaddress
import re

from email_validator import EmailNotValidError, validate_email

PHONE_RE = re.compile(r"^\+?[\d\s().-]{7,20}$")
DOMAIN_RE = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)
USERNAME_RE = re.compile(r"^@?[A-Za-z0-9._-]{2,64}$")


def classify(query: str) -> str:
    q = query.strip()
    if not q:
        return "unknown"

    try:
        ipaddress.ip_address(q)
        return "ip"
    except ValueError:
        pass

    try:
        validate_email(q, check_deliverability=False)
        return "email"
    except EmailNotValidError:
        pass

    digits = re.sub(r"[^\d+]", "", q)
    if PHONE_RE.match(q) and len(re.sub(r"\D", "", digits)) >= 7:
        return "phone"

    host = q.lower()
    if host.startswith("http://") or host.startswith("https://"):
        host = re.sub(r"^https?://", "", host).split("/")[0]
        if ":" in host and not host.count(":") > 1:
            host = host.split(":")[0]
        q_host = host
    else:
        q_host = q.lower().rstrip(".")

    if DOMAIN_RE.match(q_host):
        return "domain"

    if USERNAME_RE.match(q):
        return "username"

    return "username"


def normalize(query: str, query_type: str) -> str:
    q = query.strip()
    if query_type == "domain":
        q = re.sub(r"^https?://", "", q, flags=re.I).split("/")[0]
        if ":" in q and q.count(":") == 1:
            q = q.split(":")[0]
        return q.lower().rstrip(".")
    if query_type == "username":
        return q.lstrip("@")
    if query_type == "email":
        return q.lower()
    if query_type == "phone":
        return re.sub(r"[^\d+]", "", q)
    return q
