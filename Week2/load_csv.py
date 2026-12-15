import csv
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "data" / "expenses.csv"
OUTPUT_PATH = BASE_DIR / "data" / "expenses.json"


def load_expenses():
    loaded = []
    seen_ids = set()
    skipped_ids = []

    with INPUT_PATH.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, delimiter="\t")

        for row in reader:
            try:
                expense_id = int(row["id"])
                amount = float(row["amount"])
            except (KeyError, TypeError, ValueError):
                skipped_id = row.get("id", "").strip()
                if skipped_id:
                    skipped_ids.append(skipped_id)
                continue

            if amount <= 0:
                skipped_ids.append(str(expense_id))
                continue

            if expense_id in seen_ids:
                skipped_ids.append(str(expense_id))
                continue

            seen_ids.add(expense_id)
            employee = row["employee"].strip()

            loaded.append({
                "id": expense_id,
                "employee": employee or None,
                "category": row["category"].strip(),
                "amount": amount,
                "status": "PENDING",
            })

    with OUTPUT_PATH.open("w", encoding="utf-8") as json_file:
        json.dump(loaded, json_file, indent=2)

    print(
        f"Loaded {len(loaded)}, skipped {len(skipped_ids)} "
        f"(ids {', '.join(skipped_ids)})"
    )


if __name__ == "__main__":
    load_expenses()