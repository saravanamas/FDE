import csv
from decimal import Decimal, InvalidOperation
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


class ProductPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str | None = None
    category: str | None = None
    unit_price: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    quantity: StrictInt | None = None
    reorder_level: StrictInt | None = None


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


@app.patch("/products/{product_id}")
def patch_product(
    product_id: int,
    changes: ProductPatch,
) -> dict[str, str | int | Decimal]:
    products = read_products()
    existing = next(
        (row for row in products if row["product_id"] == str(product_id)),
        None,
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="Product not found.")

    provided_fields = changes.model_dump(exclude_unset=True)
    if any(value is None for value in provided_fields.values()):
        raise HTTPException(status_code=422, detail="PATCH fields cannot be null.")

    updated = dict(existing)
    for field, value in provided_fields.items():
        if field in {"product_name", "category"}:
            value = value.strip()
        updated[field] = value

    if not updated["product_name"].strip():
        raise HTTPException(status_code=422, detail="product_name cannot be empty.")
    if not updated["category"].strip():
        raise HTTPException(status_code=422, detail="category cannot be empty.")
    if any(
        row["product_id"] != str(product_id)
        and row["product_name"].strip().casefold()
        == updated["product_name"].strip().casefold()
        for row in products
    ):
        raise HTTPException(status_code=409, detail="Product name already exists.")

    try:
        unit_price = Decimal(str(updated["unit_price"]))
    except InvalidOperation:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid unit_price.",
        ) from None
    if (
        not unit_price.is_finite()
        or unit_price <= 0
        or max(-unit_price.as_tuple().exponent, 0) > 2
    ):
        raise HTTPException(
            status_code=422,
            detail="unit_price must be positive with at most two decimal places.",
        )

    try:
        quantity = int(updated["quantity"])
        reorder_level = int(updated["reorder_level"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid stock level.",
        ) from None
    if quantity < 0:
        raise HTTPException(status_code=422, detail="quantity must be non-negative.")
    if reorder_level < 0:
        raise HTTPException(
            status_code=422,
            detail="reorder_level must be non-negative.",
        )

    updated_row = {field: str(updated[field]) for field in CSV_FIELDS}
    products = [
        updated_row if row["product_id"] == str(product_id) else row
        for row in products
    ]
    if provided_fields:
        write_products(products)

    return {
        "product_id": product_id,
        "product_name": updated["product_name"],
        "category": updated["category"],
        "unit_price": unit_price,
        "quantity": quantity,
        "reorder_level": reorder_level,
    }