from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol
import json
import urllib.error
import urllib.request


@dataclass(frozen=True)
class HttpResponse:
    status: int
    data: Any
    headers: Mapping[str, str] | None = None


class HttpTransport(Protocol):
    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: Any | None = None,
        timeout_s: float = 30.0,
    ) -> HttpResponse: ...


class TransportError(RuntimeError):
    pass


class UrllibTransport:
    """Small dependency-free JSON HTTP transport used by REST adapters."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: Any | None = None,
        timeout_s: float = 30.0,
    ) -> HttpResponse:
        body = None if json_body is None else json.dumps(json_body).encode("utf-8")
        merged = {"Accept": "application/json", **dict(headers or {})}
        if body is not None:
            merged.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(url, data=body, headers=merged, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # nosec B310 - URL is operator-configured
                raw = resp.read()
                data = json.loads(raw.decode("utf-8")) if raw else None
                return HttpResponse(resp.status, data, dict(resp.headers.items()))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                payload = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                payload = {"raw": raw}
            raise TransportError(f"HTTP {exc.code} for {method.upper()} {url}: {payload}") from exc
        except urllib.error.URLError as exc:
            raise TransportError(f"transport error for {method.upper()} {url}: {exc.reason}") from exc
