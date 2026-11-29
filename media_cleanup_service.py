"""Receive a scheduled media inventory, decide what is stale, and delete it."""

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from cleanup_policy import CleanupSweep, stale_object_keys
from infrai import InfraiClient, InfraiError, new_sweep_id


app = FastAPI(title="Media cleanup sweep")


class CleanupResult(BaseModel):
    examined: int
    deleted: int
    deleted_keys: list[str]


def run_cleanup(sweep: CleanupSweep, client: InfraiClient) -> CleanupResult:
    keys = stale_object_keys(sweep)
    if keys:
        client.delete_objects(
            bucket=os.environ.get("MEDIA_BUCKET", "creator-media"),
            keys=keys,
            sweep_id=new_sweep_id(),
        )
    return CleanupResult(
        examined=len(sweep.records),
        deleted=len(keys),
        deleted_keys=keys,
    )


@app.post("/cleanup", response_model=CleanupResult)
def cleanup(sweep: CleanupSweep) -> CleanupResult:
    try:
        return run_cleanup(sweep, InfraiClient())
    except InfraiError as exc:
        client_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=client_status,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
