import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException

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
            if any(row.get(field) is None for field in CSV_FIELDS):
                raise HTTPException(
                    status_code=500,
                    detail="Enrollment CSV contains an incomplete record.",
                )
            enrollments.append({field: row[field] for field in CSV_FIELDS})
        return enrollments


@app.get("/enrollments")
def get_enrollments(
    course: str | None = None,
    status: str | None = None,
    search: str | None = None,
) -> list[dict[str, str]]:
    enrollments = read_enrollments()

    if course is not None:
        course_name = course.casefold()
        enrollments = [
            row for row in enrollments if row["course"].casefold() == course_name
        ]
    if status is not None:
        enrollments = [row for row in enrollments if row["status"] == status]
    if search is not None:
        search_term = search.casefold()
        enrollments = [
            row for row in enrollments if search_term in row["student_name"].casefold()
        ]
    return enrollments


@app.get("/enrollments/{enrollment_id}")
def get_enrollment(enrollment_id: int) -> dict[str, str]:
    for enrollment in read_enrollments():
        if enrollment["enrollment_id"] == str(enrollment_id):
            return enrollment
    raise HTTPException(status_code=404, detail="Enrollment not found")