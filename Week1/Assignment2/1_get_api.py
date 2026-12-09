import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException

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


def is_low_stock(product: dict[str, str]) -> bool:
    try:
        quantity = int(product["quantity"])
        reorder_level = int(product["reorder_level"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid stock level.",
        ) from None
    return quantity <= reorder_level


@app.get("/products")
def get_products(
    category: str | None = None,
    low_stock: bool | None = None,
) -> list[dict[str, str]]:
    products = read_products()

    if category is not None:
        category_name = category.casefold()
        products = [
            product
            for product in products
            if product["category"].casefold() == category_name
        ]
    if low_stock is not None:
        products = [
            product for product in products if is_low_stock(product) == low_stock
        ]
    return products


@app.get("/products/{product_id}")
def get_product(product_id: int) -> dict[str, str]:
    for product in read_products():
        if product["product_id"] == str(product_id):
            return product
    raise HTTPException(status_code=404, detail="Product not found.")