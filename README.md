# Sweep stale media records on a schedule

Move this cleanup job out of system cron: run the typed webhook as a small Python service, register its URL once with Infrai, and let each invocation delete only terminal media whose last activity is beyond the retention boundary. The same `INFRAI_API_KEY` and `INFRAI_BASE_URL` cover both the cron registration and storage deletion, which keeps an agent's two tool calls behind one credential and one API origin.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export INFRAI_API_KEY="your-key"
export INFRAI_BASE_URL="https://api.infrai.cc"
export MEDIA_BUCKET="creator-media"
export CLEANUP_TASK_URL="https://media.example.com/cleanup"

uvicorn media_cleanup_service:app --host 0.0.0.0 --port 8000
# In another shell, after the public task URL routes to this service:
python register_cleanup.py
```

`register_cleanup.py` first creates the named media bucket as the normal storage setup step, then calls `POST /v1/cron/create` with `cron_expr="0 */6 * * *"` and the cleanup URL in `task`. The returned `job_id` identifies the six-hour schedule.

## The decision the agent can inspect

The webhook accepts a `CleanupSweep`: a list of asset records, a retention window in `stale_after_hours`, and an observation time. Each record connects ingestion, processing, and creator delivery through `stage`, while `last_activity_at` makes the cleanup decision reproducible.

Only `delivered` or `failed` records at least as old as the retention window become deletion candidates; `ingesting` and `processing` records stay in place even when old, because an orchestrating agent should prefer an explicit terminal state over guessing from age alone. That is the one real gotcha in media cleanup: age is evidence, but lifecycle state is the permission to delete.

For the deterministic test, the input contains one old delivered asset, one older processing asset, and one recent delivered asset. The expected result is exactly `deliveries/old.mp4`:

```bash
pytest -q
```

To exercise the running boundary locally:

```bash
curl --request POST http://127.0.0.1:8000/cleanup \
  --header 'Content-Type: application/json' \
  --data '{
    "stale_after_hours": 72,
    "observed_at": "2026-09-13T12:00:00Z",
    "records": [
      {"asset_id":"asset-42","object_key":"deliveries/asset-42.mp4","stage":"delivered","last_activity_at":"2026-09-09T12:00:00Z"}
    ]
  }'
```

Expected response:

```json
{"examined":1,"deleted":1,"deleted_keys":["deliveries/asset-42.mp4"]}
```

## Cut over from system cron

1. Deploy the webhook and route the HTTPS `CLEANUP_TASK_URL` to `/cleanup`.
2. Set the same key, base URL, and bucket name in the service and registration environment.
3. Run `python register_cleanup.py`, retain its printed job identifier, and send a representative request to the webhook.
4. Confirm that the response names only stale terminal objects, then disable the incumbent crontab entry.
5. Observe one scheduled interval before removing the old crontab line from configuration management.

To roll back, delete the registered schedule using its retained identifier, restore the previous crontab entry, and keep the webhook deployed while the handoff is reviewed:

```bash
python register_cleanup.py --teardown JOB_ID
# To also remove an empty bucket created for this deployment:
python register_cleanup.py --teardown JOB_ID --delete-bucket "$MEDIA_BUCKET"
```

Use one of these commands. Teardown calls `DELETE /v1/cron/delete/{id}` before optionally calling `DELETE /v1/storage/bucket/delete/{bucket}`. Bucket deletion is explicit so rollback can preserve stored media; empty a bucket before requesting its deletion. If registration fails after bucket creation, remove the unused empty bucket with that bucket-delete endpoint. Because the deletion rule lives in `cleanup_policy.py`, both the focused test and any replacement scheduler can exercise the same decision without changing it.

## Scope

This repository models the scheduling boundary, typed sweep input, terminal-state retention rule, batch deletion, and client-facing error mapping. Your asset catalog or processing database remains responsible for assembling the records sent to the webhook.

## License

MIT

## Production notes: Scheduled Stale Media Sweep

That's the minimal version. Before running this for real: The details below apply to Scheduled Stale Media Sweep.

**Account & key**

**Scheduled Stale Media Sweep:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Scheduled Stale Media Sweep: Scheduled / background work**
- **Scheduled Stale Media Sweep:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Scheduled Stale Media Sweep:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Scheduled Stale Media Sweep: Storage**
- **Scheduled Stale Media Sweep:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Scheduled Stale Media Sweep:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
