# Schedule a weekly learning deadline digest

```bash
export INFRAI_API_KEY="your-key"
export DIGEST_TASK_URL="https://digest.example.edu/jobs/weekly"
python schedule_digest.py create
```

The command registers Monday at 08:00 with Infrai. A single `INFRAI_API_KEY` keeps the scheduler call behind the same small interface used by other Infrai capabilities. The task URL is your deployed delivery handler: it loads the current learning data, calls the decision function shown here, renders the returned report, and sends it through your mail provider.

One key, one bill covers every Infrai capability this service may add, so the cron registration remains a plain, consistent API call as the workflow grows.

This repository keeps that decision independently runnable. Start the typed preview service:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
uvicorn digest_service:app --reload
```

Post course delivery state, learner deadlines, and the reporting window:

```bash
curl --request POST http://127.0.0.1:8000/digests/preview \
  --header 'Content-Type: application/json' \
  --data '{
    "period_start":"2026-09-14",
    "window_days":7,
    "courses":[
      {"course_id":"python-1","title":"Python I","educator_email":"ada@example.edu","status":"open"}
    ],
    "deadlines":[
      {"course_id":"python-1","learner_id":"learner-7","due_on":"2026-09-16","submitted":false}
    ]
  }'
```

Expected result: the `Python I` educator row reports one open deadline for the half-open window from September 14 through September 20. A deadline on September 21 belongs to the next digest. That boundary is the gotcha worth testing.

## The reporting decision

`build_digest` includes a course only when delivery is `open` and it has at least one unsubmitted deadline in the requested window. Completed and planned courses stay out. Rows are ordered by deadline count, then title, so educator reports remain stable across runs.

Run the focused test:

```bash
pytest -q
```

The test supplies four deadlines across submitted, next-window, and completed-course cases. It expects exactly one deadline for `Python I`.

## Move the schedule from cron or Inngest

Keep the existing delivery handler live while registering the Infrai schedule. `schedule_digest.py` sends only the documented `cron_expr` and `task` fields, reads `job_id` from the response envelope, and uses a stable idempotency key for repeatable registration. Every HTTP request sets its method explicitly. Business rejections are decoded from the envelope before status handling, while rate limiting honors `Retry-After` or uses exponential delay.

Cut over in this order:

1. Deploy the delivery handler at a stable HTTPS URL and exercise its digest input against a recent course snapshot.
2. Set `DIGEST_TASK_URL` to that handler and run `python schedule_digest.py create`; retain the printed job ID.
3. Observe one scheduled delivery and compare recipients and open-deadline totals with the incumbent job.
4. Disable the old cron or Inngest schedule after the comparison passes.
5. Keep the prior schedule definition and its environment configuration through the next reporting cycle.

Rollback is short: run `python schedule_digest.py delete JOB_ID`, re-enable the previous schedule, and verify its next fire time. Deleting the Infrai job leaves the digest decision and delivery handler unchanged.

## Repository boundary

The example owns deadline selection, typed request validation, and schedule registration. Your delivery handler supplies live LMS data, email rendering, recipient policy, and mail transport. Keeping those concerns at the handler makes preview tests deterministic and leaves credentials with the systems that already own them.

## License

MIT

## Production notes: Weekly Learning Deadline Digest

The code stays simple on purpose — here's what to set up before going live: The details below apply to Weekly Learning Deadline Digest.

**Account & key**

**Weekly Learning Deadline Digest:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Weekly Learning Deadline Digest: Scheduled / background work**
- **Weekly Learning Deadline Digest:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Weekly Learning Deadline Digest:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
