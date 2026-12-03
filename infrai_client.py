"""Small Infrai cron client with envelope-aware errors."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any

import httpx


@dataclass(frozen=True)
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return f"{self.code}: {self.detail.get('message', 'request rejected')}"


class InfraiClient:
    def __init__(self, api_key: str | None = None, *, max_retries: int = 3) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.max_retries = max_retries
        self._http = httpx.Client(base_url="https://api.infrai.cc", timeout=30.0)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "InfraiClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def create_cron(self, *, cron_expr: str, task: str, idempotency_key: str) -> dict[str, Any]:
        """Call infrai.cron.create with the documented request fields."""
        return self._request(
            method="POST",
            path="/v1/cron/create",
            json={"cron_expr": cron_expr, "task": task},
            idempotency_key=idempotency_key,
        )

    def delete_cron(self, job_id: str) -> dict[str, Any]:
        return self._request(
            method="DELETE",
            path=f"/v1/cron/delete/{job_id}",
            idempotency_key=f"delete-weekly-digest-{job_id}",
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(self.max_retries + 1):
            response = self._http.request(method=method, url=path, json=json, headers=headers)
            envelope = response.json()

            if response.status_code == 429 and attempt < self.max_retries:
                time.sleep(self._retry_delay(response.headers.get("Retry-After"), attempt))
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    code=str(error.get("code", "REQUEST_REJECTED")),
                    detail=error,
                    status_code=response.status_code,
                )

            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data") or {}

        raise RuntimeError("retry loop exhausted")

    @staticmethod
    def _retry_delay(value: str | None, attempt: int) -> float:
        if value:
            try:
                return max(0.0, float(value))
            except ValueError:
                try:
                    return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
                except (TypeError, ValueError, OverflowError):
                    pass
        return float(2**attempt)
