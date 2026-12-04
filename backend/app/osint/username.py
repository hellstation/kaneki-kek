from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from app.osint.http import client

SITES = [
    ("GitHub", "https://github.com/{u}"),
    ("GitLab", "https://gitlab.com/{u}"),
    ("Reddit", "https://www.reddit.com/user/{u}"),
    ("Hacker News", "https://news.ycombinator.com/user?id={u}"),
    ("Keybase", "https://keybase.io/{u}"),
    ("Dev.to", "https://dev.to/{u}"),
    ("Medium", "https://medium.com/@{u}"),
    ("Docker Hub", "https://hub.docker.com/u/{u}"),
    ("npm", "https://www.npmjs.com/~{u}"),
    ("PyPI", "https://pypi.org/user/{u}"),
    ("Twitch", "https://www.twitch.tv/{u}"),
    ("Steam", "https://steamcommunity.com/id/{u}"),
    ("Pinterest", "https://www.pinterest.com/{u}/"),
    ("Telegram", "https://t.me/{u}"),
    ("About.me", "https://about.me/{u}"),
    ("Linktree", "https://linktr.ee/{u}"),
]


async def _check(name: str, url: str) -> dict[str, Any]:
    try:
        async with client() as http:
            resp = await http.get(url)
            found = resp.status_code == 200
            return {
                "site": name,
                "url": str(resp.url),
                "status_code": resp.status_code,
                "status": "Active" if found else "Inactive",
            }
    except Exception as exc:
        return {"site": name, "url": url, "status": "Inactive", "error": str(exc)}


async def run_username(username: str) -> AsyncIterator[dict[str, Any]]:
    yield {
        "event": "module",
        "id": "profiles",
        "title": "Public profiles",
        "status": "running",
        "count": 0,
    }
    tasks = [_check(name, url.format(u=username)) for name, url in SITES]
    results = await asyncio.gather(*tasks)
    found = [r for r in results if r.get("status") == "Active"]
    yield {
        "event": "module",
        "id": "profiles",
        "title": "Public profiles",
        "status": "done" if found else "empty",
        "count": len(found),
        "data": {"items": results, "found": len(found), "checked": len(results)},
    }
