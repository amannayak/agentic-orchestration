import httpx
from typing import Dict, Optional, Any
from agentic_orchestration.utils.config import settings


class APIClient:
    def __init__(self):
        self.base_url = settings.data_api.url

    async def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{self.base_url}/orders/{order_id}")
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    return None
                raise e
            except Exception as e:
                print(f"Error fetching order: {e}")
                return None

    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/orders/{order_id}/cancel"
                )
                if response.status_code == 404:
                    return {
                        "status": "failed",
                        "message": "Order not found",
                        "refunded": False,
                    }
                return response.json()
            except Exception as e:
                print(f"Error cancelling order: {e}")
                return {"status": "failed", "message": str(e), "refunded": False}

    async def search_products(self, query: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.base_url}/products", params={"query": query}
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                print(f"Error searching products: {e}")
                return {"results": []}


api_client = APIClient()
