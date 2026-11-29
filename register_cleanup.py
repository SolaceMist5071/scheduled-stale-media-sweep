"""Prepare media storage and register the periodic cleanup webhook."""

import os
import argparse

from infrai import InfraiClient


def register() -> str:
    client = InfraiClient()
    bucket = os.environ.get("MEDIA_BUCKET", "creator-media")
    task_url = os.environ["CLEANUP_TASK_URL"]
    client.create_bucket(bucket)
    return client.create_cron(cron_expr="0 */6 * * *", task=task_url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teardown", metavar="JOB_ID", help="delete the registered schedule")
    parser.add_argument("--delete-bucket", metavar="BUCKET", help="also delete this empty bucket during teardown")
    args = parser.parse_args()
    if args.delete_bucket and not args.teardown:
        parser.error("--delete-bucket requires --teardown")
    if args.teardown:
        client = InfraiClient()
        client.delete_cron(args.teardown)
        print(f"cleanup job deleted: {args.teardown}")
        if args.delete_bucket:
            client.delete_bucket(args.delete_bucket)
            print(f"media bucket deleted: {args.delete_bucket}")
    else:
        print(f"cleanup job registered: {register()}")
