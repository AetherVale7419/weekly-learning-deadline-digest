"""Typed HTTP service for deciding what belongs in an education digest."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field


class CourseDelivery(BaseModel):
    course_id: str
    title: str
    educator_email: str
    status: Literal["planned", "open", "complete"]


class LearnerDeadline(BaseModel):
    course_id: str
    learner_id: str
    due_on: date
    submitted: bool = False


class ReportingRequest(BaseModel):
    period_start: date
    window_days: int = Field(default=7, ge=1, le=31)
    courses: list[CourseDelivery]
    deadlines: list[LearnerDeadline]


class CourseDigest(BaseModel):
    course_id: str
    title: str
    educator_email: str
    open_deadlines: int


class DigestReport(BaseModel):
    period_start: date
    period_end: date
    courses: list[CourseDigest]
    total_open_deadlines: int


def build_digest(request: ReportingRequest) -> DigestReport:
    period_end = request.period_start + timedelta(days=request.window_days)
    course_rows: list[CourseDigest] = []

    for course in request.courses:
        if course.status != "open":
            continue
        count = sum(
            1
            for deadline in request.deadlines
            if deadline.course_id == course.course_id
            and not deadline.submitted
            and request.period_start <= deadline.due_on < period_end
        )
        if count:
            course_rows.append(
                CourseDigest(
                    course_id=course.course_id,
                    title=course.title,
                    educator_email=course.educator_email,
                    open_deadlines=count,
                )
            )

    course_rows.sort(key=lambda row: (-row.open_deadlines, row.title))
    return DigestReport(
        period_start=request.period_start,
        period_end=period_end,
        courses=course_rows,
        total_open_deadlines=sum(row.open_deadlines for row in course_rows),
    )


app = FastAPI(title="Edtech weekly digest")


@app.post("/digests/preview", response_model=DigestReport)
def preview_digest(request: ReportingRequest) -> DigestReport:
    return build_digest(request)
