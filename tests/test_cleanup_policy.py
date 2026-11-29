from datetime import datetime, timezone

from cleanup_policy import CleanupSweep, MediaRecord, MediaStage, stale_object_keys


def test_sweep_deletes_only_stale_terminal_media() -> None:
    observed_at = datetime(2026, 9, 13, 12, tzinfo=timezone.utc)
    sweep = CleanupSweep(
        observed_at=observed_at,
        stale_after_hours=72,
        records=[
            MediaRecord(
                asset_id="asset-delivered",
                object_key="deliveries/old.mp4",
                stage=MediaStage.DELIVERED,
                last_activity_at=datetime(2026, 9, 9, 12, tzinfo=timezone.utc),
            ),
            MediaRecord(
                asset_id="asset-processing",
                object_key="ingest/still-processing.mp4",
                stage=MediaStage.PROCESSING,
                last_activity_at=datetime(2026, 9, 8, 12, tzinfo=timezone.utc),
            ),
            MediaRecord(
                asset_id="asset-recent",
                object_key="deliveries/recent.mp4",
                stage=MediaStage.DELIVERED,
                last_activity_at=datetime(2026, 9, 12, 12, tzinfo=timezone.utc),
            ),
        ],
    )

    assert stale_object_keys(sweep) == ["deliveries/old.mp4"]
