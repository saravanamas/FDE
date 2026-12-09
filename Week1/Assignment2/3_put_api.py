import csv
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt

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


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str
    category: str
    unit_price: Decimal = Field(gt=0, decimal_places=2)
    quantity: StrictInt
    reorder_level: StrictInt


def read_products() -> list[dict[str, str]]:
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


@app.put("/products/{product_id}")
def update_product(
    product_id: int,
    product: ProductUpdate,
) -> dict[str, str | int | Decimal]:
    product_name = product.product_name.strip()
    category = product.category.strip()
    if not product_name:
        raise HTTPException(status_code=422, detail="product_name cannot be empty.")
    if not category:
        raise HTTPException(status_code=422, detail="category cannot be empty.")
    if product.quantity < 0:
        raise HTTPException(status_code=422, detail="quantity must be non-negative.")
    if product.reorder_level < 0:
        raise HTTPException(
            status_code=422,
            detail="reorder_level must be non-negative.",
        )

    products = read_products()
    existing = next(
        (row for row in products if row["product_id"] == str(product_id)),
        None,
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    if any(
        row["product_id"] != str(product_id)
        and row["product_name"].strip().casefold() == product_name.casefold()
        for row in products
    ):
        raise HTTPException(status_code=409, detail="Product name already exists.")

    updated_product = {
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "unit_price": product.unit_price,
        "quantity": product.quantity,
        "reorder_level": product.reorder_level,
    }
    updated_row = {field: str(updated_product[field]) for field in CSV_FIELDS}
    products = [
        updated_row if row["product_id"] == str(product_id) else row
        for row in products
    ]
    write_products(products)
    return updated_product