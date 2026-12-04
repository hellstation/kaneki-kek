import httpx

TIMEOUT = httpx.Timeout(20.0, connect=8.0)
HEADERS = {
    "User-Agent": "Kaneki-Recon/1.0 (OSINT research; public sources only)",
    "Accept": "application/json, text/plain, */*",
}


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS, follow_redirects=True, verify=True)
