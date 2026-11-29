"""Small Infrai REST client for the capabilities used by this example."""

import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import requests


BASE_URL = os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc")


@dataclass
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return f"{self.code}: {self.detail.get('message', 'Infrai request rejected')}"


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Idempotency-Key": idempotency_key,
        }
        for attempt in range(4):
            response = requests.request(
                method=method,
                url=f"{self.base_url}{path}",
                json=body,
                headers=headers,
                timeout=30,
            )
            try:
                envelope = response.json()
            except requests.exceptions.JSONDecodeError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "INFRAI_REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            response.raise_for_status()
            return envelope.get("data") or {}
        raise RuntimeError("Infrai retry policy exhausted")

    def create_cron(self, cron_expr: str, task: str) -> str:
        data = self._request(
            "POST",
            "/v1/cron/create",
            body={"cron_expr": cron_expr, "task": task},
            idempotency_key=f"media-cleanup-cron:{cron_expr}:{task}",
        )
        return str(data["job_id"])

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/storage/bucket/create",
            body={"name": name},
            idempotency_key=f"media-cleanup-bucket:{name}",
        )

    def delete_cron(self, job_id: str) -> dict[str, Any]:
        return self._request(
            "DELETE",
            f"/v1/cron/delete/{quote(job_id, safe='')}",
            body={},
            idempotency_key=f"media-cleanup-cron-delete:{job_id}",
        )

    def delete_bucket(self, bucket: str) -> dict[str, Any]:
        return self._request(
            "DELETE",
            f"/v1/storage/bucket/delete/{quote(bucket, safe='')}",
            body={},
            idempotency_key=f"media-cleanup-bucket-delete:{bucket}",
        )

    def delete_objects(self, bucket: str, keys: list[str], sweep_id: str) -> dict[str, Any]:
        safe_bucket = quote(bucket, safe="")
        return self._request(
            "POST",
            f"/v1/storage/object/delete_batch/{safe_bucket}",
            body={"keys": keys, "idempotency_key": sweep_id},
            idempotency_key=sweep_id,
        )


infrai = InfraiClient


def new_sweep_id() -> str:
    return f"media-sweep-{uuid.uuid4()}"
