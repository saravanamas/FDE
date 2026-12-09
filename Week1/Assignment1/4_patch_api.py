import csv
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, StrictInt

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


class EnrollmentPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_name: str | None = None
    email: str | None = None
    course: str | None = None
    fee_paid: StrictInt | None = None
    status: str | None = None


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


@app.patch("/enrollments/{enrollment_id}")
def patch_enrollment(
    enrollment_id: int,
    changes: EnrollmentPatch,
) -> dict[str, str | int]:
    enrollments = read_enrollments()
    existing = next(
        (row for row in enrollments if row["enrollment_id"] == str(enrollment_id)),
        None,
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="Enrollment not found.")

    provided_fields = changes.model_dump(exclude_unset=True)
    if any(value is None for value in provided_fields.values()):
        raise HTTPException(
            status_code=422,
            detail="PATCH fields cannot be null.",
        )

    updated = dict(existing)
    for field, value in provided_fields.items():
        if field in {"student_name", "email"}:
            value = value.strip()
        updated[field] = value

    if not updated["student_name"].strip():
        raise HTTPException(status_code=422, detail="student_name cannot be empty.")
    email = updated["email"].strip()
    local_part = email.partition("@")[0]
    if (
        not EMAIL_PATTERN.fullmatch(email)
        or local_part.startswith(".")
        or local_part.endswith(".")
        or ".." in local_part
    ):
        raise HTTPException(status_code=422, detail="email must have a valid format.")
    if updated["course"] not in COURSE_FEES:
        raise HTTPException(status_code=422, detail="course is not allowed.")

    try:
        fee_paid = int(updated["fee_paid"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Enrollment CSV contains an invalid fee_paid value.",
        ) from None
    if fee_paid < 0:
        raise HTTPException(status_code=422, detail="fee_paid must be non-negative.")
    course_fee = COURSE_FEES[updated["course"]]
    if fee_paid > course_fee:
        raise HTTPException(
            status_code=422,
            detail="fee_paid cannot exceed the total course fee.",
        )
    if updated["status"] not in ALLOWED_STATUSES:
        raise HTTPException(status_code=422, detail="status is not allowed.")
    if updated["status"] == "Completed" and fee_paid != course_fee:
        raise HTTPException(
            status_code=422,
            detail="Enrollment can be completed only after full payment.",
        )
    if existing["status"] == "Cancelled" and updated["status"] != "Cancelled":
        raise HTTPException(
            status_code=422,
            detail="Cancelled enrollments cannot be reactivated or completed.",
        )
    if any(
        row["enrollment_id"] != str(enrollment_id)
        and row["email"].strip().casefold() == email.casefold()
        for row in enrollments
    ):
        raise HTTPException(status_code=409, detail="Email is already enrolled.")

    updated["email"] = email
    updated_row = {field: str(updated[field]) for field in CSV_FIELDS}
    enrollments = [
        updated_row if row["enrollment_id"] == str(enrollment_id) else row
        for row in enrollments
    ]
    if provided_fields:
        write_enrollments(enrollments)

    return {
        "enrollment_id": enrollment_id,
        "student_name": updated["student_name"],
        "email": updated["email"],
        "course": updated["course"],
        "fee_paid": fee_paid,
        "status": updated["status"],
    }