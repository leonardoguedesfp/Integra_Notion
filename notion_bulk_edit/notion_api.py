"""Wrapper fino da REST API do Notion com rate-limit e tratamento de erros."""
from __future__ import annotations

import time
from typing import Any, Iterator

import requests

from . import config


class NotionAPIError(RuntimeError):
    """Erro retornado pela API do Notion (status != 2xx)."""

    def __init__(self, status: int, message: str, code: str | None = None) -> None:
        self.status = status
        self.code = code
        super().__init__(f"HTTP {status}{f' [{code}]' if code else ''}: {message}")


class NotionClient:
    """Cliente HTTP minimalista para a API do Notion."""

    def __init__(self, token: str | None = None, version: str | None = None,
                 rps: float | None = None) -> None:
        self.token = (token or config.NOTION_TOKEN).strip()
        self.version = (version or config.NOTION_VERSION).strip()
        self.rps = rps or config.RATE_LIMIT_RPS
        self._min_interval = 1.0 / self.rps if self.rps > 0 else 0.0
        self._last_call: float = 0.0
        self._session = requests.Session()

    # --- internas -----------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": self.version,
            "Content-Type": "application/json",
        }

    def _throttle(self) -> None:
        now = time.monotonic()
        wait = self._min_interval - (now - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    def _request(self, method: str, path: str, *,
                 json: dict | None = None, params: dict | None = None) -> dict:
        self._throttle()
        url = f"{config.NOTION_API_BASE}{path}"
        try:
            resp = self._session.request(
                method, url, headers=self._headers(),
                json=json, params=params, timeout=30,
            )
        except requests.RequestException as exc:
            raise NotionAPIError(0, f"falha de rede: {exc}") from exc

        if resp.status_code == 429:
            retry = float(resp.headers.get("Retry-After", "1"))
            time.sleep(retry)
            return self._request(method, path, json=json, params=params)

        if not resp.ok:
            try:
                data = resp.json()
                msg = data.get("message", resp.text)
                code = data.get("code")
            except ValueError:
                msg, code = resp.text, None
            raise NotionAPIError(resp.status_code, msg, code)

        if not resp.content:
            return {}
        return resp.json()

    # --- endpoints ----------------------------------------------------------
    def me(self) -> dict:
        """GET /v1/users/me — usado para validar o token."""
        return self._request("GET", "/v1/users/me")

    def get_page(self, page_id: str) -> dict:
        """GET /v1/pages/{id}."""
        return self._request("GET", f"/v1/pages/{page_id}")

    def update_page(self, page_id: str, properties: dict) -> dict:
        """PATCH /v1/pages/{id} com {properties: ...}."""
        return self._request("PATCH", f"/v1/pages/{page_id}",
                             json={"properties": properties})

    def query_data_source(self, data_source_id: str, *,
                          filter_properties: list[str] | None = None,
                          page_size: int = 100) -> Iterator[dict]:
        """Itera por todas as páginas da data source paginando o cursor."""
        cursor: str | None = None
        params = {}
        if filter_properties:
            params["filter_properties"] = filter_properties
        while True:
            body: dict[str, Any] = {"page_size": page_size}
            if cursor:
                body["start_cursor"] = cursor
            data = self._request(
                "POST",
                f"/v1/data_sources/{data_source_id}/query",
                json=body, params=params or None,
            )
            for result in data.get("results", []):
                yield result
            if not data.get("has_more"):
                return
            cursor = data.get("next_cursor")
            if not cursor:
                return
