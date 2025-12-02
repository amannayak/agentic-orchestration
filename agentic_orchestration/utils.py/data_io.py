import json
from datetime import datetime, timedelta, timezone
from agentic_orchestration.utils.config import settings


class DataManager:
    def __init__(self):
        self.products = self.load_data(settings.local_data.products_json_path)
        self.orders = self.load_data(settings.local_data.orders_json_path)

    def load_data(self, fpath) -> dict:
        with open(fpath, "r") as f:
            return json.load(f)

    async def save_data(self, fpath, data) -> None:
        with open(fpath, "w") as f:
            json.dump(data, f)

    def get_product_name(self, product_id) -> str:
        return self.products[product_id]["name"]

    async def get_order_data(self, order_id) -> dict:
        return self.orders[order_id]

    def check_order_exists(self, order_id) -> bool:
        return order_id in self.orders.keys()

    def is_order_cancellable(self, order_id) -> tuple[bool, str]:
        if self.orders[order_id]["status"] in ["delivered", "cancelled"]:
            return False, "Order is already cancelled or delivered"

        order_created_at = self.orders[order_id]["created_at"]
        order_created_at_iso = datetime.fromisoformat(
            order_created_at.replace("Z", "+00:00")
        )
        current_time = datetime.now(timezone.utc)
        time_diff = current_time - order_created_at_iso
        if time_diff < timedelta(hours=24):
            return True, "Order is cancellable"

        return False, "Order is not cancellable as it is older than 24 hours"

    async def cancel_order(self, order_id):
        if self.is_order_cancellable(order_id):
            self.orders[order_id]["status"] = "cancelled"
            self.orders[order_id]["last_updated"] = datetime.now(
                timezone.utc
            ).isoformat()
            await self.save_data(settings.local_data.orders_json_path, self.orders)
            return True
        else:
            return False


data_manager = DataManager()
