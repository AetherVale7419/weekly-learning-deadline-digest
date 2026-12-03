from datetime import date

from digest_service import ReportingRequest, build_digest


def test_digest_counts_only_unsubmitted_deadlines_in_the_week_for_open_courses() -> None:
    request = ReportingRequest.model_validate(
        {
            "period_start": "2026-09-14",
            "window_days": 7,
            "courses": [
                {"course_id": "python-1", "title": "Python I", "educator_email": "ada@example.edu", "status": "open"},
                {"course_id": "history-2", "title": "History II", "educator_email": "lin@example.edu", "status": "complete"},
            ],
            "deadlines": [
                {"course_id": "python-1", "learner_id": "l-1", "due_on": "2026-09-16", "submitted": False},
                {"course_id": "python-1", "learner_id": "l-2", "due_on": "2026-09-17", "submitted": True},
                {"course_id": "python-1", "learner_id": "l-3", "due_on": "2026-09-21", "submitted": False},
                {"course_id": "history-2", "learner_id": "l-4", "due_on": "2026-09-18", "submitted": False},
            ],
        }
    )

    report = build_digest(request)

    assert report.period_end == date(2026, 9, 21)
    assert report.total_open_deadlines == 1
    assert [(row.title, row.open_deadlines) for row in report.courses] == [("Python I", 1)]
