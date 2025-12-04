from agentic_orchestration.agents.base import BaseAgent
from agentic_orchestration.utils.api_client import api_client
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    ToolCall,
    TrackingInfo,
)
from datetime import datetime


class TrackingAgent(BaseAgent):
    def __init__(self):
        super().__init__("TrackingAgent")

    async def process(
        self, message: AgentMessage, context: AgentContext
    ) -> AgentResponse:
        tool_calls = []
        order_id = self.get_order_id(message.content, context)

        if not order_id:
            self.log_action("order_id_missing", {"message": message.content})
            return self.create_order_id_request_response()

        if not self.validate_order_id(order_id):
            self.log_action("invalid_order_format", {"order_id": order_id})
            return self.create_invalid_order_format_response(order_id)

        self.log_action("tracking_order", {"order_id": order_id})

        try:
            order_data = await api_client.get_order(order_id)
        except Exception as e:
            self.logger.error(f"Error fetching order {order_id}: {e}")
            return self.create_error_response(
                f"I encountered an error while fetching order {order_id}. Please try again later.",
                confidence=0.0,
            )

        if not order_data:
            self.log_action("order_not_found", {"order_id": order_id})
            return self.create_order_not_found_response(order_id)

        tool_calls.append(
            ToolCall(
                tool_name="GetOrderStatus",
                input_data={"order_id": order_id},
                result=order_data,
                success=True,
            )
        )

        tracking_info = self._create_tracking_info(order_id, order_data)
        return self._format_tracking_response(tracking_info, tool_calls, context)

    def _create_tracking_info(self, order_id: str, order_data: dict) -> TrackingInfo:
        return TrackingInfo(
            order_id=order_id,
            status=order_data["status"],
            tracking_number=order_data.get("tracking_number"),
            estimated_delivery_date=order_data.get("estimated_delivery_date"),
            shipping_address=order_data.get("shipping_address"),
            last_updated=datetime.utcnow().isoformat(),
        )

    def _format_tracking_response(
        self, tracking: TrackingInfo, tool_calls: list, context: AgentContext
    ) -> AgentResponse:
        status_display = tracking.status.replace("_", " ").title()

        response_parts = [
            f"Here's the status of your order {tracking.order_id}:",
            "",
            f"**Status:** {status_display}",
        ]

        if tracking.tracking_number:
            response_parts.append(f"**Tracking Number:** {tracking.tracking_number}")

        if tracking.estimated_delivery_date:
            response_parts.append(
                f"**Estimated Delivery:** {tracking.estimated_delivery_date}"
            )

        if tracking.shipping_address:
            response_parts.append(f"**Shipping To:** {tracking.shipping_address}")

        response_parts.append("")

        status_messages = {
            "processing": "Your order is currently being processed and will ship soon!",
            "shipped": "Great news! Your order is on its way!",
            "delivered": "Your order has been delivered!",
            "cancelled": "This order has been cancelled.",
            "returned": "This order has been returned.",
        }

        if tracking.status in status_messages:
            response_parts.append(status_messages[tracking.status])

        response_text = "\n".join(response_parts)

        self.log_action(
            "tracking_info_provided",
            {"order_id": tracking.order_id, "status": tracking.status},
        )

        return AgentResponse(
            response=response_text,
            agent_name=self.name,
            tool_calls=tool_calls,
            confidence=1.0,
            updated_context=AgentContext(
                session_id=context.session_id,
                extracted_entities={"order_id": tracking.order_id},
            ),
        )
