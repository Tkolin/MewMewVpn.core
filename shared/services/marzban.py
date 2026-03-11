from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class MarzbanClient:
    def __init__(self, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self._token: str | None = None
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)

    async def _authenticate(self) -> None:
        resp = await self._client.post(
            "/api/admin/token",
            data={"username": self.username, "password": self.password},
        )
        resp.raise_for_status()
        self._token = resp.json()["access_token"]

    async def _get_headers(self) -> dict[str, str]:
        if not self._token:
            await self._authenticate()
        return {"Authorization": f"Bearer {self._token}"}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        max_retries: int = 3,
    ) -> dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                headers = await self._get_headers()
                resp = await self._client.request(method, path, headers=headers, json=json)
                if resp.status_code == 401:
                    await self._authenticate()
                    headers = await self._get_headers()
                    resp = await self._client.request(method, path, headers=headers, json=json)
                resp.raise_for_status()
                if resp.status_code == 204:
                    return {}
                return resp.json()
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "Marzban request %s %s attempt %d failed: %s",
                    method,
                    path,
                    attempt + 1,
                    exc,
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(2**attempt)
        raise last_exc  # type: ignore[misc]

    async def create_user(
        self,
        username: str,
        *,
        ip_limit: int = 0,
        data_limit: int = 0,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "username": username,
            "proxies": {"vless": {"flow": "xtls-rprx-vision"}},
            "inbounds": {"vless": ["VLESS TCP REALITY"]},
            "ip_limit": ip_limit,
            "status": "active",
        }
        if data_limit > 0:
            payload["data_limit"] = data_limit
        return await self._request("POST", "/api/user", json=payload)

    async def get_user(self, username: str) -> dict[str, Any]:
        return await self._request("GET", f"/api/user/{username}")

    async def update_user(self, username: str, **kwargs: Any) -> dict[str, Any]:
        return await self._request("PUT", f"/api/user/{username}", json=kwargs)

    async def delete_user(self, username: str) -> dict[str, Any]:
        return await self._request("DELETE", f"/api/user/{username}")

    async def get_links(self, username: str) -> list[str]:
        result = await self._request("GET", f"/api/user/{username}")
        return result.get("links", [])

    async def get_system_stats(self) -> dict[str, Any]:
        return await self._request("GET", "/api/system")

    async def set_ip_limit(self, username: str, ip_limit: int) -> dict[str, Any]:
        return await self.update_user(username, ip_limit=ip_limit)

    async def close(self) -> None:
        await self._client.aclose()


_clients: dict[str, MarzbanClient] = {}


def get_marzban_client(base_url: str, username: str, password: str) -> MarzbanClient:
    key = f"{base_url}:{username}"
    if key not in _clients:
        _clients[key] = MarzbanClient(base_url, username, password)
    return _clients[key]


def get_default_client() -> MarzbanClient:
    from shared.config import settings

    return get_marzban_client(
        settings.marzban_default_url,
        settings.marzban_default_username,
        settings.marzban_default_password,
    )


async def close_all_clients() -> None:
    for client in _clients.values():
        await client.close()
    _clients.clear()
