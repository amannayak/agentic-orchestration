import json
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import logging
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

app = FastAPI(title="Mock E-commerce API")


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_FILE = os.path.join(BASE_DIR, "mock_data/orders.json")
PRODUCTS_FILE = os.path.join(BASE_DIR, "mock_data/products.json")

orders: Dict = {}
products: Dict = {}


def load_data():
    """Load data from JSON files."""
    global orders, products
    try:
        with open(ORDERS_FILE, "r") as f:
            orders = json.load(f)
        with open(PRODUCTS_FILE, "r") as f:
            products = json.load(f)
        logger.info("Loaded %d orders and %d products.", len(orders), len(products))
    except FileNotFoundError:
        logger.exception("Failed to load data")
        raise HTTPException(status_code=500, detail="Failed to load data")


@app.on_event("startup")
async def startup_event():
    load_data()


class OrderCancelResponse(BaseModel):
    status: str
    message: str
    refunded: bool


class ProductSearchResponse(BaseModel):
    results: List[Dict]


@app.get("/")
async def root():
    return {"message": "Mock E-commerce API is running"}


@app.get("/orders/{order_id}")
async def get_order(order_id: str):
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")
    return orders[order_id]


@app.post("/orders/{order_id}/cancel", response_model=OrderCancelResponse)
async def cancel_order(order_id: str):
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")

    order = orders[order_id]

    if order["status"] in ["cancelled", "delivered", "returned"]:
        return OrderCancelResponse(
            status="failed",
            message=f"Order cannot be cancelled because it is already {order['status']}.",
            refunded=False,
        )

    created_at_str = order["created_at"]

    if created_at_str.endswith("Z"):
        created_at_str = created_at_str[:-1] + "+00:00"

    try:
        created_at = datetime.fromisoformat(created_at_str)
    except ValueError:
        created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)

    if now - created_at > timedelta(hours=24):
        return OrderCancelResponse(
            status="failed",
            message="Order cannot be cancelled because it was placed more than 24 hours ago.",
            refunded=False,
        )

    # Perform cancellation
    orders[order_id]["status"] = "cancelled"
    orders[order_id]["last_updated"] = now.isoformat()

    # mock cancel order response

    return OrderCancelResponse(
        status="cancelled",
        message="Order has been successfully cancelled.",
        refunded=True,
    )


@app.get("/products")
async def list_products(query: Optional[str] = Query(None, min_length=1)):
    if not query:
        return {"products": list(products.values())}

    query = query.lower()
    results = []
    for pid, prod in products.items():
        if (
            query in prod["name"].lower()
            or query in prod.get("short_description", "").lower()
            or query in prod.get("category", "").lower()
        ):
            results.append(prod)

    return {"results": results}


@app.get("/products/{product_id}")
async def get_product(product_id: str):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    return products[product_id]
