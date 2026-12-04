from __future__ import annotations

import asyncio
import ssl
import socket
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

import dns.asyncresolver
import dns.exception
import dns.rdatatype

from app.osint.http import client

COMMON_PREFIXES = [
    "www", "mail", "smtp", "imap", "pop", "ftp", "api", "cdn", "dev", "staging",
    "test", "admin", "portal", "vpn", "ns1", "ns2", "mx", "webmail", "blog",
    "shop", "app", "static", "img", "images", "assets", "m", "mobile", "beta",
    "git", "status", "docs", "support", "help", "auth", "sso", "remote",
    "cloud", "db", "sql", "redis", "grafana", "monitor", "news", "forum",
]


async def _resolve(name: str, rdtype: str) -> list[str]:
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = 6.0
    try:
        answers = await resolver.resolve(name, rdtype)
        values: set[str] = set()
        for rdata in answers:
            text = rdata.to_text().strip().rstrip(".")
            if rdtype == "MX":
                parts = text.split(None, 1)
                text = parts[1] if len(parts) == 2 else text
            values.add(text)
        return sorted(values)
    except Exception:
        return []


async def _probe_host(host: str) -> dict[str, Any]:
    ipv4 = await _resolve(host, "A")
    ipv6 = await _resolve(host, "AAAA")
    active = bool(ipv4 or ipv6)
    return {
        "host": host,
        "ip": ipv4[0] if ipv4 else (ipv6[0] if ipv6 else None),
        "ipv4": ipv4,
        "ipv6": ipv6,
        "status": "Active" if active else "Inactive",
    }


async def crt_sh_subdomains(domain: str) -> list[str]:
    url = f"https://crt.sh/?q=%25.{domain}&output=json"
    found: set[str] = set()
    try:
        async with client() as http:
            resp = await http.get(url)
            if resp.status_code != 200:
                return []
            data = resp.json()
            if not isinstance(data, list):
                return []
            for row in data:
                name = str(row.get("name_value") or "")
                for part in name.split("\n"):
                    host = part.strip().lower().rstrip(".")
                    if host.startswith("*."):
                        host = host[2:]
                    if host.endswith("." + domain) or host == domain:
                        if "*" not in host:
                            found.add(host)
    except Exception:
        return []
    found.add(domain)
    found.add("www." + domain)
    return sorted(found)


async def brute_common(domain: str) -> list[str]:
    names = [f"{p}.{domain}" for p in COMMON_PREFIXES]
    results = await asyncio.gather(*[_probe_host(n) for n in names], return_exceptions=True)
    out = []
    for item in results:
        if isinstance(item, dict) and item.get("status") == "Active":
            out.append(item["host"])
    return out


async def dns_records(domain: str) -> dict[str, Any]:
    types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "CAA"]
    records: dict[str, list[str]] = {}
    for rdtype in types:
        records[rdtype] = await _resolve(domain, rdtype)
    return records


async def rdap_whois(domain: str) -> dict[str, Any]:
    info: dict[str, Any] = {
        "registrar": None,
        "created": None,
        "expires": None,
        "updated": None,
        "status": [],
        "nameservers": [],
        "source": None,
    }
    try:
        async with client() as http:
            resp = await http.get(f"https://rdap.org/domain/{domain}")
            if resp.status_code == 200:
                data = resp.json()
                info["source"] = "RDAP"
                events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
                info["created"] = events.get("registration")
                info["expires"] = events.get("expiration")
                info["updated"] = events.get("last changed") or events.get("last update of RDAP database")
                info["status"] = data.get("status") or []
                info["nameservers"] = [
                    ns.get("ldhName") for ns in data.get("nameservers", []) if ns.get("ldhName")
                ]
                for ent in data.get("entities", []):
                    roles = ent.get("roles") or []
                    if "registrar" in roles:
                        vcard = ent.get("vcardArray", [None, []])[1]
                        for item in vcard:
                            if item and item[0] == "fn":
                                info["registrar"] = item[3]
                return info
    except Exception:
        pass

    try:
        import whois

        data = await asyncio.to_thread(whois.whois, domain)
        info["source"] = "WHOIS"
        info["registrar"] = _first(data.get("registrar"))
        info["created"] = _fmt_date(data.get("creation_date"))
        info["expires"] = _fmt_date(data.get("expiration_date"))
        info["updated"] = _fmt_date(data.get("updated_date"))
        status = data.get("status")
        if isinstance(status, list):
            info["status"] = [str(s) for s in status]
        elif status:
            info["status"] = [str(status)]
        ns = data.get("name_servers") or []
        if isinstance(ns, str):
            ns = [ns]
        info["nameservers"] = [str(n).lower() for n in ns]
    except Exception as exc:
        info["error"] = str(exc)
    return info


def _first(value: Any) -> Any:
    if isinstance(value, list) and value:
        return value[0]
    return value


def _fmt_date(value: Any) -> str | None:
    value = _first(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if value is None:
        return None
    return str(value)


async def ip_information(ips: list[str]) -> list[dict[str, Any]]:
    out = []
    async with client() as http:
        for ip in ips[:8]:
            try:
                resp = await http.get(f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,isp,org,as,asname,query,lat,lon,timezone,reverse")
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("status") == "success":
                        out.append(data)
            except Exception:
                continue
    return out


async def http_information(domain: str) -> dict[str, Any]:
    result: dict[str, Any] = {"urls": []}
    async with client() as http:
        for scheme in ("https", "http"):
            url = f"{scheme}://{domain}"
            try:
                resp = await http.get(url)
                title = None
                text = resp.text[:8000] if resp.text else ""
                if "<title" in text.lower():
                    start = text.lower().find("<title")
                    start = text.find(">", start) + 1
                    end = text.lower().find("</title>", start)
                    if end > start:
                        title = text[start:end].strip()
                result["urls"].append(
                    {
                        "url": str(resp.url),
                        "status_code": resp.status_code,
                        "server": resp.headers.get("server"),
                        "content_type": resp.headers.get("content-type"),
                        "title": title,
                        "headers": {k: v for k, v in list(resp.headers.items())[:24]},
                    }
                )
            except Exception as exc:
                result["urls"].append({"url": url, "error": str(exc)})
    return result


async def ssl_information(domain: str) -> dict[str, Any]:
    def _fetch() -> dict[str, Any]:
        ctx = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=8) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                cipher = ssock.cipher()
                version = ssock.version()
        if not cert:
            return {"error": "Certificate unavailable"}
        sans = []
        for typ, val in cert.get("subjectAltName", []):
            if typ == "DNS":
                sans.append(val)
        subject = {k: v for t in cert.get("subject", []) for k, v in t}
        issuer = {k: v for t in cert.get("issuer", []) for k, v in t}
        return {
            "subject": subject,
            "issuer": issuer,
            "not_before": cert.get("notBefore"),
            "not_after": cert.get("notAfter"),
            "serial": cert.get("serialNumber"),
            "sans": sans,
            "tls_version": version,
            "cipher": cipher[0] if cipher else None,
        }

    try:
        return await asyncio.to_thread(_fetch)
    except Exception as exc:
        return {"error": str(exc)}


def _count_records(payload: dict[str, Any]) -> int:
    n = 0
    for key, value in payload.items():
        if key in {"error", "status"}:
            continue
        if isinstance(value, list):
            n += len(value)
        elif isinstance(value, dict):
            n += 1
        elif value not in (None, "", []):
            n += 1
    return n


async def run_domain(domain: str) -> AsyncIterator[dict[str, Any]]:
    yield {
        "event": "module",
        "id": "subdomains",
        "title": "Discovered subdomains",
        "status": "running",
        "count": 0,
    }

    ct, brute = await asyncio.gather(crt_sh_subdomains(domain), brute_common(domain))
    hosts = sorted(set(ct) | set(brute) | {domain})
    probed = await asyncio.gather(*[_probe_host(h) for h in hosts], return_exceptions=True)
    subdomains = [p for p in probed if isinstance(p, dict)]
    subdomains.sort(key=lambda x: (x["status"] != "Active", x["host"]))

    yield {
        "event": "module",
        "id": "subdomains",
        "title": "Discovered subdomains",
        "status": "done",
        "count": len(subdomains),
        "data": {"items": subdomains, "source": "crt.sh + DNS"},
    }

    yield {"event": "module", "id": "dns", "title": "DNS A / AAAA records", "status": "running", "count": 0}
    records = await dns_records(domain)
    aaaa = records.get("A", []) + records.get("AAAA", [])
    yield {
        "event": "module",
        "id": "dns",
        "title": "DNS A / AAAA records",
        "status": "done" if aaaa else "empty",
        "count": len(aaaa),
        "data": {
            "ipv4": records.get("A", []),
            "ipv6": records.get("AAAA", []),
            "resolved": bool(aaaa),
        },
    }

    yield {"event": "module", "id": "whois", "title": "WHOIS registrar", "status": "running", "count": 0}
    whois_data = await rdap_whois(domain)
    whois_count = sum(1 for k, v in whois_data.items() if v and k != "error")
    yield {
        "event": "module",
        "id": "whois",
        "title": "WHOIS registrar",
        "status": "done" if whois_count else "error",
        "count": whois_count,
        "data": whois_data,
    }

    extra_blocks = [
        ("mx", "MX Records", records.get("MX", [])),
        ("ns", "NS Records", records.get("NS", [])),
        ("txt", "TXT Records", records.get("TXT", [])),
        ("cname", "CNAME Records", records.get("CNAME", [])),
    ]
    for mid, title, items in extra_blocks:
        yield {
            "event": "module",
            "id": mid,
            "title": title,
            "status": "done" if items else "empty",
            "count": len(items),
            "data": {"items": items},
        }

    ips = records.get("A", [])[:5]
    yield {"event": "module", "id": "ipinfo", "title": "IP Information", "status": "running", "count": 0}
    ipinfo = await ip_information(ips)
    yield {
        "event": "module",
        "id": "ipinfo",
        "title": "IP Information",
        "status": "done" if ipinfo else "empty",
        "count": len(ipinfo),
        "data": {"items": ipinfo},
    }

    asn_items = []
    for row in ipinfo:
        if row.get("as"):
            asn_items.append(
                {
                    "ip": row.get("query"),
                    "asn": row.get("as"),
                    "asname": row.get("asname"),
                    "isp": row.get("isp"),
                    "org": row.get("org"),
                }
            )
    yield {
        "event": "module",
        "id": "asn",
        "title": "ASN Information",
        "status": "done" if asn_items else "empty",
        "count": len(asn_items),
        "data": {"items": asn_items},
    }

    yield {"event": "module", "id": "http", "title": "HTTP Information", "status": "running", "count": 0}
    http_data = await http_information(domain)
    yield {
        "event": "module",
        "id": "http",
        "title": "HTTP Information",
        "status": "done" if http_data.get("urls") else "empty",
        "count": len(http_data.get("urls", [])),
        "data": http_data,
    }

    yield {"event": "module", "id": "ssl", "title": "SSL/TLS Certificate", "status": "running", "count": 0}
    ssl_data = await ssl_information(domain)
    ssl_ok = "error" not in ssl_data
    yield {
        "event": "module",
        "id": "ssl",
        "title": "SSL/TLS Certificate",
        "status": "done" if ssl_ok else "error",
        "count": 1 if ssl_ok else 0,
        "data": ssl_data,
    }
