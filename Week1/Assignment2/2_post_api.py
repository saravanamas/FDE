import csv
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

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


class ProductCreate(BaseModel):
    product_name: str
    category: str
    unit_price: Decimal = Field(gt=0, decimal_places=2)
    quantity: StrictInt
    reorder_level: StrictInt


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


@app.post("/products", status_code=201)
def create_product(product: ProductCreate) -> dict[str, str | int | Decimal]:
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
    if any(
        row["product_name"].strip().casefold() == product_name.casefold()
        for row in products
    ):
        raise HTTPException(status_code=409, detail="Product name already exists.")

    existing_ids = {int(row["product_id"]) for row in products}
    product_id = max(existing_ids, default=0) + 1
    while product_id in existing_ids:
        product_id += 1

    new_product = {
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "unit_price": product.unit_price,
        "quantity": product.quantity,
        "reorder_level": product.reorder_level,
    }
    products.append(
        {field: str(new_product[field]) for field in CSV_FIELDS}
    )
    write_products(products)
    return new_product