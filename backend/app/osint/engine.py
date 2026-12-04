from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any, Callable

from app.osint.ai import build_report
from app.osint.classify import classify, normalize
from app.osint.domain import run_domain
from app.osint.email import run_email
from app.osint.ip import run_ip
from app.osint.phone import run_phone
from app.osint.username import run_username

Runner = Callable[[str], AsyncIterator[dict[str, Any]]]

RUNNERS: dict[str, Runner] = {
    "domain": run_domain,
    "ip": run_ip,
    "email": run_email,
    "username": run_username,
    "phone": run_phone,
}

TYPE_LABELS = {
    "domain": "domain",
    "ip": "IP",
    "email": "email",
    "username": "username",
    "phone": "phone",
}


async def stream_search(query: str, mode: str) -> AsyncIterator[str]:
    query_type = classify(query)
    target = normalize(query, query_type)
    runner = RUNNERS.get(query_type)

    def pack(event: str, data: dict[str, Any]) -> str:
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"

    yield pack(
        "meta",
        {
            "query": target,
            "original": query,
            "query_type": query_type,
            "type_label": TYPE_LABELS.get(query_type, query_type),
            "mode": mode,
        },
    )

    if runner is None:
        yield pack("fail", {"message": "Could not detect query type"})
        yield pack("done", {"status": "error", "record_count": 0})
        return

    modules: list[dict[str, Any]] = []
    record_count = 0

    try:
        async for item in runner(target):
            if item.get("status") in {"done", "empty", "error"}:
                modules = [m for m in modules if m.get("id") != item.get("id")]
                modules.append(item)
                record_count = sum(int(m.get("count") or 0) for m in modules if m.get("status") != "running")
            yield pack("module", item)
            yield pack("progress", {"record_count": record_count, "modules": len(modules)})
    except Exception as exc:
        yield pack("fail", {"message": str(exc)})

    if mode == "ai":
        report = build_report(target, query_type, modules)
        ai_mod = {
            "event": "module",
            "id": "ai",
            "title": "AI Analysis",
            "status": "done",
            "count": len(report["facts"]),
            "data": report,
        }
        modules.append(ai_mod)
        record_count += len(report["facts"])
        yield pack("module", ai_mod)

    yield pack(
        "done",
        {
            "status": "done",
            "record_count": record_count,
            "query": target,
            "query_type": query_type,
            "modules": modules,
        },
    )
