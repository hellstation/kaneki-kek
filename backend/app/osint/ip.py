from __future__ import annotations

import socket
from collections.abc import AsyncIterator
from typing import Any

from app.osint.domain import http_information, ssl_information
from app.osint.http import client


async def run_ip(ip: str) -> AsyncIterator[dict[str, Any]]:
    yield {"event": "module", "id": "geo", "title": "Geolocation and network", "status": "running", "count": 0}
    geo: dict[str, Any] = {}
    try:
        async with client() as http:
            resp = await http.get(
                f"http://ip-api.com/json/{ip}?fields=status,message,continent,country,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,reverse,query,mobile,proxy,hosting"
            )
            if resp.status_code == 200:
                geo = resp.json()
    except Exception as exc:
        geo = {"error": str(exc)}
    yield {
        "event": "module",
        "id": "geo",
        "title": "Geolocation and network",
        "status": "done" if geo.get("status") == "success" else "error",
        "count": len([k for k, v in geo.items() if v]),
        "data": geo,
    }

    yield {"event": "module", "id": "rdap", "title": "RDAP", "status": "running", "count": 0}
    rdap: dict[str, Any] = {}
    try:
        async with client() as http:
            resp = await http.get(f"https://rdap.org/ip/{ip}")
            if resp.status_code == 200:
                data = resp.json()
                rdap = {
                    "handle": data.get("handle"),
                    "name": data.get("name"),
                    "type": data.get("type"),
                    "country": data.get("country"),
                    "startAddress": data.get("startAddress"),
                    "endAddress": data.get("endAddress"),
                    "cidr": [n.get("ip6prefix") or n.get("ip4prefix") or n for n in data.get("cidr0_cidrs", [])][:8],
                    "status": data.get("status"),
                }
    except Exception as exc:
        rdap = {"error": str(exc)}
    yield {
        "event": "module",
        "id": "rdap",
        "title": "RDAP",
        "status": "done" if rdap and "error" not in rdap else "error",
        "count": len([k for k, v in rdap.items() if v]),
        "data": rdap,
    }

    yield {"event": "module", "id": "ptr", "title": "Reverse DNS", "status": "running", "count": 0}
    ptr = None
    try:
        ptr = socket.gethostbyaddr(ip)[0]
    except Exception:
        ptr = None
    yield {
        "event": "module",
        "id": "ptr",
        "title": "Reverse DNS",
        "status": "done" if ptr else "empty",
        "count": 1 if ptr else 0,
        "data": {"hostname": ptr},
    }

    if ptr:
        yield {"event": "module", "id": "http", "title": "HTTP Information", "status": "running", "count": 0}
        http_data = await http_information(ptr)
        yield {
            "event": "module",
            "id": "http",
            "title": "HTTP Information",
            "status": "done",
            "count": len(http_data.get("urls", [])),
            "data": http_data,
        }
        yield {"event": "module", "id": "ssl", "title": "SSL/TLS Certificate", "status": "running", "count": 0}
        ssl_data = await ssl_information(ptr)
        yield {
            "event": "module",
            "id": "ssl",
            "title": "SSL/TLS Certificate",
            "status": "done" if "error" not in ssl_data else "error",
            "count": 0 if "error" in ssl_data else 1,
            "data": ssl_data,
        }
