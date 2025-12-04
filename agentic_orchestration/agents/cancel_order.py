from openai._compat import model_dump
from agentic_orchestration.agents.base import BaseAgent
from agentic_orchestration.utils.api_client import api_client
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    ToolCall,
    OrderValidationResult,
    CancellationResult,
)


class CancellationAgent(BaseAgent):
    """Agent for handling order cancellations."""

    def __init__(self):
        super().__init__("CancellationAgent")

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

        self.log_action("order_id_validated", {"order_id": order_id})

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

        get_order_result = OrderValidationResult(
            is_valid=True,
            order_id=order_id,
            order_exists=True,
            error_message=None,
            order_data=order_data,
        )

        tool_calls.append(
            ToolCall(
                tool_name="get_order_data",
                input_data={"order_id": order_id},
                result=model_dump(get_order_result),
                success=True,
                error=None,
            )
        )

        self.log_action(
            "order_data_retrieved",
            {"order_id": order_id, "order_status": order_data["status"]},
        )

        try:
            cancel_response = await api_client.cancel_order(order_id)
        except Exception as e:
            self.logger.error(f"Error cancelling order {order_id}: {e}")
            return self.create_error_response(
                f"I encountered an error while trying to cancel order {order_id}. Please try again later.",
                confidence=0.0,
                requires_user_input=False,
            )

        success = cancel_response["status"] == "cancelled"

        cancellation_result = CancellationResult(
            success=success,
            order_id=order_id,
            previous_status=order_data["status"],
            new_status="cancelled" if success else order_data["status"],
            message=cancel_response["message"],
            refund_amount=order_data["amount"] if cancel_response["refunded"] else None,
            refund_currency=order_data["currency"]
            if cancel_response["refunded"]
            else None,
        )

        tool_calls.append(
            ToolCall(
                tool_name="cancel_order",
                input_data={"order_id": order_id},
                result=model_dump(cancellation_result),
                success=success,
                error=None if success else cancel_response["message"],
            )
        )

        if success:
            self.log_action(
                "order_cancelled_successfully",
                {
                    "order_id": order_id,
                    "refund_amount": cancellation_result.refund_amount,
                },
            )
        else:
            self.log_action(
                "order_cancellation_failed",
                {"order_id": order_id, "reason": cancel_response["message"]},
            )

        return AgentResponse(
            response=cancellation_result.message,
            agent_name=self.name,
            tool_calls=tool_calls,
            handover=None,
            next_agent=None,
            updated_context=AgentContext(
                session_id=context.session_id,
                extracted_entities={"order_id": order_id},
            ),
            confidence=1.0,
            requires_user_input=False,
        )
