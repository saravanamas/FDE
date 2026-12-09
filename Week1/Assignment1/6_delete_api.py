import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response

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


def read_enrollments(file_path: Path) -> list[dict[str, str]]:
    with file_path.open(mode="r", newline="", encoding="utf-8") as csvfile:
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


def delete_from_csv(file_path: Path, enrollment_id: int) -> bool:
    enrollments = read_enrollments(file_path)
    target_id = str(enrollment_id)
    remaining = [
        row for row in enrollments if row["enrollment_id"] != target_id
    ]
    if len(remaining) == len(enrollments):
        return False

    with file_path.open(mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(remaining)
    return True


@app.delete(
    "/enrollments/{enrollment_id}",
    status_code=204,
    response_class=Response,
)
def delete_enrollment(enrollment_id: int) -> Response:
    if not delete_from_csv(CSV_FILE, enrollment_id):
        raise HTTPException(status_code=404, detail="Enrollment not found.")
    return Response(status_code=204)