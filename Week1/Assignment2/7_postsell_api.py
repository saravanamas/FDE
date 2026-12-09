import csv
from decimal import Decimal, InvalidOperation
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


class SaleRequest(BaseModel):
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


@app.post("/products/{product_id}/sell")
def sell_product(
    product_id: int,
    sale: SaleRequest,
) -> dict[str, int | Decimal]:
    if sale.quantity <= 0:
        raise HTTPException(
            status_code=422,
            detail="Sale quantity must be a positive integer.",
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
        available_quantity = int(product["quantity"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid quantity.",
        ) from None
    if available_quantity < 0:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains a negative quantity.",
        )
    if sale.quantity > available_quantity:
        raise HTTPException(
            status_code=409,
            detail="Insufficient stock for this sale.",
        )

    try:
        unit_price = Decimal(product["unit_price"])
    except InvalidOperation:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid unit_price.",
        ) from None
    if not unit_price.is_finite() or unit_price <= 0:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid unit_price.",
        )

    remaining_quantity = available_quantity - sale.quantity
    product["quantity"] = str(remaining_quantity)
    write_products(products)

    return {
        "product_id": product_id,
        "sold_quantity": sale.quantity,
        "remaining_quantity": remaining_quantity,
        "total_amount": unit_price * sale.quantity,
    }