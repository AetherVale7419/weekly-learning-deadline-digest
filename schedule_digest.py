"""Register or remove the weekly digest delivery schedule."""

from __future__ import annotations

import argparse
import hashlib
import os

from infrai_client import InfraiClient


def register_weekly_digest(task_url: str) -> str:
    schedule = "0 8 * * 1"
    stable_key = hashlib.sha256(f"weekly-edtech-digest:{task_url}:{schedule}".encode()).hexdigest()
    with InfraiClient() as infrai:
        result = infrai.create_cron(
            cron_expr=schedule,
            task=task_url,
            idempotency_key=f"weekly-edtech-digest-{stable_key}",
        )
    return str(result["job_id"])


def remove_weekly_digest(job_id: str) -> None:
    with InfraiClient() as infrai:
        infrai.delete_cron(job_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage the weekly education digest schedule")
    subcommands = parser.add_subparsers(dest="command", required=True)
    create = subcommands.add_parser("create")
    create.add_argument("--task-url", default=os.environ.get("DIGEST_TASK_URL"))
    delete = subcommands.add_parser("delete")
    delete.add_argument("job_id")
    args = parser.parse_args()

    if args.command == "create":
        if not args.task_url:
            parser.error("create requires --task-url or DIGEST_TASK_URL")
        print(register_weekly_digest(args.task_url))
    else:
        remove_weekly_digest(args.job_id)
        print(f"removed {args.job_id}")


if __name__ == "__main__":
    main()
