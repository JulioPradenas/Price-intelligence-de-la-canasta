from typing import Any

import requests

ODEPA_CKAN_BASE = "https://datos.odepa.gob.cl"
USER_AGENT = "pic-canasta/0.1 (+https://github.com/juliopradenas/price-intelligence-de-la-canasta)"


class CkanError(RuntimeError):
    pass


def ckan_session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    return session


def package_search(
    query: str,
    *,
    rows: int = 20,
    start: int = 0,
    base_url: str = ODEPA_CKAN_BASE,
    session: requests.Session | None = None,
    timeout: float = 60,
) -> dict[str, Any]:
    http = session or ckan_session()
    url = f"{base_url.rstrip('/')}/api/3/action/package_search"
    response = http.get(url, params={"q": query, "rows": rows, "start": start}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("success"):
        error = payload.get("error") or "package_search failed"
        raise CkanError(str(error))
    result = payload.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("results"), list):
        raise CkanError("package_search no trajo results")
    return result


def package_show(
    package_id: str,
    *,
    base_url: str = ODEPA_CKAN_BASE,
    session: requests.Session | None = None,
    timeout: float = 60,
) -> dict[str, Any]:
    http = session or ckan_session()
    url = f"{base_url.rstrip('/')}/api/3/action/package_show"
    response = http.get(url, params={"id": package_id}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("success"):
        error = payload.get("error") or "package_show failed"
        raise CkanError(str(error))
    result = payload.get("result")
    if not isinstance(result, dict):
        raise CkanError("package_show no trajo result")
    return result
