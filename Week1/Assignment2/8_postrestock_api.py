import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StrictInt

app = FastAPI()
CSV_FILE = Path(__file__).resolve().with_name("inventory.csv")
CSV_FIELDS = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]


class RestockRequest(BaseModel):
    quantity: StrictInt


def read_products() -> list[dict[str, str]]:
    if not CSV_FILE.exists():
        return []

    with CSV_FILE.open(mode="r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        if reader.fieldnames != CSV_FIELDS:
            raise HTTPException(
                status_code=500,
                detail="Inventory CSV has an invalid header.",
            )

        products = []
        for row in reader:
            product_id = row.get("product_id")
            if product_id is None or not product_id.isdigit():
                continue
            if None in row or any(row.get(field) is None for field in CSV_FIELDS):
                raise HTTPException(
                    status_code=500,
                    detail="Inventory CSV contains an incomplete record.",
                )
            products.append({field: row[field] for field in CSV_FIELDS})
        return products


def write_products(products: list[dict[str, str]]) -> None:
    with CSV_FILE.open(mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(products)


@app.post("/products/{product_id}/restock")
def restock_product(
    product_id: int,
    restock: RestockRequest,
) -> dict[str, int]:
    if restock.quantity <= 0:
        raise HTTPException(
            status_code=422,
            detail="Restock quantity must be a positive integer.",
        )

    products = read_products()
    target_id = str(product_id)
    product = next(
        (row for row in products if row["product_id"] == target_id),
        None,
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")

    try:
        current_quantity = int(product["quantity"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid quantity.",
        ) from None
    if current_quantity < 0:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains a negative quantity.",
        )

    new_quantity = current_quantity + restock.quantity
    product["quantity"] = str(new_quantity)
    write_products(products)

    return {
        "product_id": product_id,
        "added_quantity": restock.quantity,
        "new_quantity": new_quantity,
    }