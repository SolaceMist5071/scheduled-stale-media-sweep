"""Business rules for deciding which media records a cleanup sweep may delete."""

from datetime import datetime, timedelta, timezone
from enum import Enum

from pydantic import BaseModel, Field


class MediaStage(str, Enum):
    INGESTING = "ingesting"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    FAILED = "failed"


class MediaRecord(BaseModel):
    asset_id: str = Field(min_length=1)
    object_key: str = Field(min_length=1)
    stage: MediaStage
    last_activity_at: datetime


class CleanupSweep(BaseModel):
    records: list[MediaRecord]
    stale_after_hours: int = Field(default=72, ge=1, le=8760)
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def stale_object_keys(sweep: CleanupSweep) -> list[str]:
    """Return terminal media object keys at or beyond the retention boundary."""
    cutoff = sweep.observed_at - timedelta(hours=sweep.stale_after_hours)
    terminal = {MediaStage.DELIVERED, MediaStage.FAILED}
    return sorted(
        {
            record.object_key
            for record in sweep.records
            if record.stage in terminal and record.last_activity_at <= cutoff
        }
    )
