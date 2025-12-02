from agentic_orchestration.agents.base_agent import BaseAgent
from agentic_orchestration.utils.data_io import data_manager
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
            return self._request_order_id()

        if not self.validate_order_id(order_id):
            return self._invalid_order_id_response(order_id)

        self.log_action("tracking_order", {"order_id": order_id})

        if not data_manager.check_order_exists(order_id):
            return self._order_not_found_response(order_id)

        order_data = await data_manager.get_order_data(order_id)

        tool_calls.append(
            ToolCall(
                tool_name="GetOrderStatus",
                input_data={"order_id": order_id},
                result=order_data,
                success=order_data is not None,
            )
        )

        tracking_info = self._create_tracking_info(order_id, order_data)

        return self._format_tracking_response(tracking_info, tool_calls)

    def _request_order_id(self) -> AgentResponse:
        return AgentResponse(
            response="I can help you track your order! Please provide your order ID in the format ORD-XXXX (for example, ORD-1234).",
            agent_name=self.name,
            tool_calls=[],
            handover=None,
            next_agent=None,
            updated_context=None,
            confidence=1.0,
            requires_user_input=True,
        )

    def _invalid_order_id_response(self, order_id: str) -> AgentResponse:
        return AgentResponse(
            response=f"The order ID '{order_id}' doesn't appear to be in the correct format. Order IDs should be in the format ORD-XXXX (for example, ORD-1234). Could you please check and provide the correct order ID?",
            agent_name=self.name,
            tool_calls=[],
            confidence=1.0,
            requires_user_input=True,
        )

    def _order_not_found_response(self, order_id: str) -> AgentResponse:
        return AgentResponse(
            response=f"The order ID '{order_id}' doesn't exist in our system. Could you please check and provide the correct order ID?",
            agent_name=self.name,
            tool_calls=[],
            confidence=1.0,
            requires_user_input=True,
        )

    def _create_tracking_info(self, order_id: str, order_data: dict) -> TrackingInfo:
        """Create structured tracking information"""

        return TrackingInfo(
            order_id=order_id,
            status=order_data["status"],
            tracking_number=order_data.get("tracking_number"),
            estimated_delivery_date=order_data.get("estimated_delivery_date"),
            shipping_address=order_data.get("shipping_address"),
            last_updated=datetime.utcnow().isoformat(),
        )

    def _format_tracking_response(
        self, tracking: TrackingInfo, tool_calls: list
    ) -> AgentResponse:
        """Format tracking information into natural language"""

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

        if tracking.status == "processing":
            response_parts.append(
                "Your order is currently being processed and will ship soon!"
            )
        elif tracking.status == "shipped":
            response_parts.append("Great news! Your order is on its way!")
        elif tracking.status == "delivered":
            response_parts.append("Your order has been delivered!")
        elif tracking.status == "cancelled":
            response_parts.append("This order has been cancelled.")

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
        )
