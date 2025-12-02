from openai._compat import model_dump
from agentic_orchestration.agents.base_agent import BaseAgent
from agentic_orchestration.utils.data_io import data_manager
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    ToolCall,
    OrderValidationResult,
    CancellationEligibility,
    CancellationResult,
)


class CancellationAgent(BaseAgent):
    def __init__(self):
        super().__init__("CancellationAgent")

    async def process(
        self, message: AgentMessage, context: AgentContext
    ) -> AgentResponse:
        tool_calls = []
        validation = self._validate_order_id_structured(message.content, context)
        if not validation.is_valid or not validation.order_exists:
            return self._create_validation_error_response(validation)
        order_id = validation.order_id
        self.log_action("order_id_validated", {"order_id": order_id})

        order_data = await data_manager.get_order_data(order_id)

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
                tool_input={"order_id": order_id},
                result=model_dump(get_order_result),
                success=True,
                error_message=None,
            )
        )

        self.log_action(
            "order_data_retrieved",
            {"order_id": order_id, "order_status": order_data["status"]},
        )

        cancellation_eligibility = self._validate_order_cancellability(order_id)

        if cancellation_eligibility.eligible:
            self.log_action(
                "order_eligible_for_cancellation",
                {"order_id": order_id, "order_status": order_data["status"]},
            )

            cancellation_result = await self._cancel_order(order_id, order_data)

            tool_calls.append(
                ToolCall(
                    tool_name="cancel_order",
                    tool_input={"order_id": order_id},
                    result=model_dump(cancellation_result),
                    success=True,
                    error_message=None,
                )
            )

            self.log_action(
                "order_cancelled",
                {"order_id": order_id, "order_status": order_data["status"]},
            )

            return AgentResponse(
                response=cancellation_result.message,
                agent_name=self.agent_name,
                tool_calls=tool_calls,
                handover=None,
                next_agent=None,
                updated_context=None,
                confidence=1.0,
                requires_user_input=False,
            )
        else:
            self.log_action(
                "order_not_eligible_for_cancellation",
                {"order_id": order_id, "order_status": order_data["status"]},
            )

            return AgentResponse(
                response=cancellation_eligibility.reason,
                agent_name=self.agent_name,
                tool_calls=tool_calls,
                handover=None,
                next_agent=None,
                updated_context=None,
                confidence=1.0,
                requires_user_input=False,
            )

    def _validate_order_id_structured(
        self, message_content: str, context: AgentContext
    ) -> OrderValidationResult:
        order_id = self.get_order_id(message_content, context)

        if not order_id:
            return OrderValidationResult(
                is_valid=False,
                order_id=None,
                order_exists=None,
                error_message="I'd be happy to help cancel your order. Could you please provide your order ID? It should be in the format ORD-XXXX (for example, ORD-1234).",
            )

        if not self.validate_order_id(order_id):
            return OrderValidationResult(
                is_valid=False,
                order_id=order_id,
                order_exists=False,
                error_message=f"The order ID '{order_id}' doesn't seem to be in the correct format. Order IDs should be in the format ORD-XXXX (for example, ORD-1234). Could you please check and provide the correct order ID?",
            )

        if not data_manager.check_order_exists(order_id):
            return OrderValidationResult(
                is_valid=False,
                order_id=order_id,
                order_exists=False,
                error_message=f"The order ID '{order_id}' doesn't exist in our system. Could you please check and provide the correct order ID?",
            )

        return OrderValidationResult(
            is_valid=True,
            order_id=order_id,
            order_exists=True,
            error_message=None,
            order_data=data_manager.get_order_data(order_id),
        )

    def _validate_order_cancellability(self, order_id: str) -> CancellationEligibility:
        is_eligible, reason = data_manager.is_order_cancellable(order_id)

        if not is_eligible:
            return CancellationEligibility(
                eligible=False,
                reason=reason,
                order_status=data_manager.get_order_data(order_id)["status"],
            )
        else:
            return CancellationEligibility(
                eligible=True,
                reason=reason,
                order_status=data_manager.get_order_data(order_id)["status"],
            )

    async def _cancel_order(
        self, order_id: str, order_data: dict
    ) -> CancellationResult:
        try:
            await data_manager.cancel_order(order_id)
            return CancellationResult(
                success=True,
                order_id=order_id,
                previous_status=order_data["status"],
                new_status="cancelled",
                refund_amount=order_data["amount"],
                refund_currency=order_data["currency"],
                message=f"Order {order_id} has been successfully cancelled",
            )
        except Exception as e:
            self.logger.error("Error cancelling order  %s: %s", order_id, str(e))
            return CancellationResult(
                success=False,
                order_id=order_id,
                previous_status=order_data["status"],
                new_status=order_data["status"],
                refund_amount=None,
                refund_currency=None,
                message=f"Failed to cancel order {order_id}: {str(e)}",
            )

    def _create_validation_error_response(
        self, validation: OrderValidationResult
    ) -> AgentResponse:
        return AgentResponse(
            response=validation.error_message,
            agent_name=self.agent_name,
            tool_calls=[],
            handover=None,
            next_agent=None,
            updated_context=None,
            confidence=0.0,
            requires_user_input=True,
        )
