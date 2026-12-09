import csv
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StrictInt

app = FastAPI()
CSV_FILE = Path(__file__).resolve().with_name("enrollments.csv")
CSV_FIELDS = [
    "enrollment_id",
    "student_name",
    "email",
    "course",
    "fee_paid",
    "status",
]
COURSE_FEES = {
    "Python": 12000,
    "Playwright": 15000,
    "FastAPI": 10000,
}
ALLOWED_STATUSES = {"Active", "Completed", "Cancelled"}
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)


class EnrollmentUpdate(BaseModel):
    student_name: str
    email: str
    course: str
    fee_paid: StrictInt
    status: str


def read_enrollments() -> list[dict[str, str]]:
    with CSV_FILE.open(mode="r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        if reader.fieldnames != CSV_FIELDS:
            raise HTTPException(
                status_code=500,
                detail="Enrollment CSV has an invalid header.",
            )

        enrollments = []
        for row in reader:
            enrollment_id = row.get("enrollment_id")
            if enrollment_id is None or not enrollment_id.isdigit():
                continue
            if None in row or any(row.get(field) is None for field in CSV_FIELDS):
                raise HTTPException(
                    status_code=500,
                    detail="Enrollment CSV contains an incomplete record.",
                )
            enrollments.append({field: row[field] for field in CSV_FIELDS})
        return enrollments


def write_enrollments(enrollments: list[dict[str, str]]) -> None:
    with CSV_FILE.open(mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(enrollments)


@app.put("/enrollments/{enrollment_id}")
def update_enrollment(
    enrollment_id: int,
    enrollment: EnrollmentUpdate,
) -> dict[str, str | int]:
    student_name = enrollment.student_name.strip()
    email = enrollment.email.strip()
    course = enrollment.course
    fee_paid = enrollment.fee_paid
    status = enrollment.status

    if not student_name:
        raise HTTPException(status_code=422, detail="student_name cannot be empty.")
    local_part = email.partition("@")[0]
    if (
        not EMAIL_PATTERN.fullmatch(email)
        or local_part.startswith(".")
        or local_part.endswith(".")
        or ".." in local_part
    ):
        raise HTTPException(status_code=422, detail="email must have a valid format.")
    if course not in COURSE_FEES:
        raise HTTPException(status_code=422, detail="course is not allowed.")
    if fee_paid < 0:
        raise HTTPException(status_code=422, detail="fee_paid must be non-negative.")
    if fee_paid > COURSE_FEES[course]:
        raise HTTPException(
            status_code=422,
            detail="fee_paid cannot exceed the total course fee.",
        )
    if status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=422, detail="status is not allowed.")
    if status == "Completed" and fee_paid != COURSE_FEES[course]:
        raise HTTPException(
            status_code=422,
            detail="Enrollment can be completed only after full payment.",
        )

    enrollments = read_enrollments()
    existing = next(
        (row for row in enrollments if row["enrollment_id"] == str(enrollment_id)),
        None,
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="Enrollment not found.")
    if existing["status"] == "Cancelled" and status != "Cancelled":
        raise HTTPException(
            status_code=422,
            detail="Cancelled enrollments cannot be reactivated or completed.",
        )
    if any(
        row["enrollment_id"] != str(enrollment_id)
        and row["email"].casefold() == email.casefold()
        for row in enrollments
    ):
        raise HTTPException(status_code=409, detail="Email is already enrolled.")

    updated_enrollment = {
        "enrollment_id": enrollment_id,
        "student_name": student_name,
        "email": email,
        "course": course,
        "fee_paid": fee_paid,
        "status": status,
    }
    updated_row = {
        field: str(updated_enrollment[field]) for field in CSV_FIELDS
    }
    enrollments = [
        updated_row if row["enrollment_id"] == str(enrollment_id) else row
        for row in enrollments
    ]
    write_enrollments(enrollments)
    return updated_enrollment