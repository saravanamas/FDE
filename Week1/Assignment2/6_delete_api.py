import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response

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


def read_products(file_path: Path) -> list[dict[str, str]]:
    if not file_path.exists():
        return []

    with file_path.open(mode="r", newline="", encoding="utf-8") as csvfile:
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


def write_products(file_path: Path, products: list[dict[str, str]]) -> None:
    with file_path.open(mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(products)


@app.delete(
    "/products/{product_id}",
    status_code=204,
    response_class=Response,
)
def delete_product(product_id: int) -> Response:
    products = read_products(CSV_FILE)
    target_id = str(product_id)
    product = next(
        (row for row in products if row["product_id"] == target_id),
        None,
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")

    try:
        quantity = int(product["quantity"])
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains an invalid quantity.",
        ) from None
    if quantity < 0:
        raise HTTPException(
            status_code=500,
            detail="Inventory CSV contains a negative quantity.",
        )
    if quantity > 0:
        raise HTTPException(
            status_code=409,
            detail="Product cannot be deleted while stock remains.",
        )

    products = [row for row in products if row["product_id"] != target_id]
    write_products(CSV_FILE, products)
    return Response(status_code=204)