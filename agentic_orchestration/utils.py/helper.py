import json 
from datetime import datetime, timedelta, timezone

class OrderManager:
    def __init__(self):
        self.products = self.load_data("agentic_orchestration/mock_data/products.json")
        self.orders = self.load_data("agentic_orchestration/mock_data/orders.json")
        
    def load_data(self, fpath):
        with open(fpath, "r") as f:
            return json.load(f)

    def get_product_name(self, product_id): 
        return self.products[product_id]["name"]
    
    def get_order_status(self, order_id):
        return self.orders[order_id]["status"]
    
    def is_order_cancellable(self, order_id) -> bool:
        order_created_at = self.orders[order_id]["created_at"] 
        order_created_at_iso = datetime.fromisoformat(order_created_at.replace("Z", "+00:00"))
        current_time = datetime.now(timezone.utc)
        time_diff = current_time - order_created_at_iso
        if time_diff < timedelta(hours=24):
            return True
        return False
    
    def get_order_estimated_delivery_date(self, order_id):
        return self.orders[order_id]["estimated_delivery_date"]

    def get_ordered_product_id(self, order_id):
        return self.orders[order_id]["product_id"]