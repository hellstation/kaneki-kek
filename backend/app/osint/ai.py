from __future__ import annotations

from typing import Any


def build_report(query: str, query_type: str, modules: list[dict[str, Any]]) -> dict[str, Any]:
    facts: list[str] = []
    gaps: list[str] = []

    for mod in modules:
        title = mod.get("title", mod.get("id"))
        status = mod.get("status")
        data = mod.get("data") or {}
        count = mod.get("count") or 0

        if status == "error":
            gaps.append(f"{title}: source error. {data.get('error', '')}".strip())
            continue
        if status == "empty" or count == 0:
            gaps.append(f"{title}: no public records found.")
            continue

        if mod.get("id") == "subdomains":
            active = [i["host"] for i in data.get("items", []) if i.get("status") == "Active"]
            facts.append(f"Subdomains found: {count}, active: {len(active)}.")
            if active[:12]:
                facts.append("Active: " + ", ".join(active[:12]) + ("…" if len(active) > 12 else "."))
        elif mod.get("id") == "dns":
            facts.append(
                f"DNS A: {', '.join(data.get('ipv4') or []) or 'none'}. "
                f"AAAA: {', '.join(data.get('ipv6') or []) or 'none'}."
            )
        elif mod.get("id") == "whois":
            facts.append(
                f"Registrar: {data.get('registrar') or 'n/a'}. "
                f"Created: {data.get('created') or 'n/a'}. "
                f"Expires: {data.get('expires') or 'n/a'}."
            )
        elif mod.get("id") == "ssl" and "error" not in data:
            issuer = (data.get("issuer") or {}).get("organizationName") or (data.get("issuer") or {}).get("commonName")
            facts.append(f"TLS certificate issued by {issuer or 'unknown issuer'}, valid until {data.get('not_after')}.")
        elif mod.get("id") == "http":
            for u in data.get("urls", []):
                if u.get("status_code"):
                    facts.append(f"HTTP {u.get('status_code')} at {u.get('url')} (server={u.get('server') or 'n/a'}).")
        elif mod.get("id") == "ipinfo":
            for row in data.get("items", []):
                facts.append(
                    f"IP {row.get('query')}: {row.get('country')}, {row.get('city')}, ASN {row.get('as')} ({row.get('isp')})."
                )
        elif mod.get("id") == "geo":
            facts.append(
                f"IP {data.get('query')}: {data.get('country')}, {data.get('city')}, {data.get('as')} / {data.get('isp')}."
            )
        elif mod.get("id") == "profiles":
            found = [i["site"] for i in data.get("items", []) if i.get("status") == "Active"]
            facts.append("Public profiles: " + (", ".join(found) if found else "none found") + ".")
        elif mod.get("id") == "parse":
            facts.append(
                f"Number {data.get('international')}: region {data.get('region')}, "
                f"valid={data.get('valid')}, carrier={data.get('carrier') or 'n/a'}, "
                f"location={data.get('location') or 'n/a'}."
            )
        elif mod.get("id") == "identity":
            facts.append(
                f"Email {data.get('email')}: {data.get('validity') or ('valid' if data.get('valid') else 'invalid')}."
                + (f" {data.get('reason')}" if data.get("reason") else "")
            )
        elif mod.get("id") == "gravatar":
            facts.append("Gravatar: found." if data.get("found") else "Gravatar: not found.")
        elif mod.get("id") in {"mx", "ns", "txt", "cname"}:
            items = data.get("items") or []
            if items:
                facts.append(f"{title}: {'; '.join(str(i) for i in items[:8])}.")
        else:
            facts.append(f"{title}: {count} records.")

    summary = (
        f"Summary for “{query}” (type: {query_type}). "
        f"Only facts from completed modules are listed. Nothing is inferred."
    )
    return {
        "summary": summary,
        "facts": facts,
        "gaps": gaps,
        "disclaimer": "This report uses collected public data only. Missing fields are not filled in.",
    }
