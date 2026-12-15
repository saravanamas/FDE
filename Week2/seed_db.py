import json
from pathlib import Path

from database import get_connection


BASE_DIR = Path(__file__).resolve().parent
EXPENSES_PATH = BASE_DIR / "data" / "expenses.json"


def seed_expenses():
    with EXPENSES_PATH.open("r", encoding="utf-8") as json_file:
        expenses = json.load(json_file)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("TRUNCATE TABLE expenses")
            cursor.executemany(
                """
                INSERT INTO expenses (id, employee, category, amount, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        expense["id"],
                        expense["employee"],
                        expense["category"],
                        expense["amount"],
                        expense["status"],
                    )
                    for expense in expenses
                ],
            )

    print(f"Seeded {len(expenses)} expenses")


if __name__ == "__main__":
    seed_expenses()
