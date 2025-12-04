from abc import ABC, abstractmethod
from typing import Dict, Any
import logging
from datetime import datetime
from agentic_orchestration.services.data_model import (
    AgentMessage,
    AgentContext,
    AgentResponse,
)
from agentic_orchestration.utils.config import settings
import re

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all agents.

    All agents must implement the process() method which takes an AgentMessage
    and AgentContext, and returns an AgentResponse.
    """

    def __init__(self, name: str):
        self.name = name
        self.num_last_messages = settings.agent.chat_history_length
        self.logger = logging.getLogger(f"agent.{name}")

    @abstractmethod
    async def process(
        self, message: AgentMessage, context: AgentContext
    ) -> AgentResponse:
        """
        Process a message and return a structured response.

        Args:
            message: The user's message
            context: Current conversation context

        Returns:
            AgentResponse with structured output
        """
        pass

    def log_action(self, action: str, details: Dict[str, Any]):
        """Log agent actions for observability"""
        self.logger.info(
            f"[{self.name}] {action}",
            extra={
                "agent": self.name,
                "action": action,
                "details": details,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    def extract_order_id(self, text: str) -> str:
        pattern = r"ORD-\d{4}"
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0).upper() if match else None

    def extract_product_id(self, text: str) -> str:
        pattern = r"PROD-\d{4}"
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0).upper() if match else None

    def validate_order_id(self, order_id: str) -> bool:
        """Validate order ID format"""
        return bool(re.match(r"^ORD-\d{4}$", order_id))

    def get_order_id(self, message_content: str, context: AgentContext) -> str | None:
        """Extract order ID from message or context."""
        order_id = self.extract_order_id(message_content)
        if not order_id and "order_id" in context.extracted_entities:
            order_id = context.extracted_entities["order_id"]

        if not order_id:
            return None

        return order_id

    def create_error_response(
        self,
        message: str,
        confidence: float = 0.0,
        requires_user_input: bool = True,
    ) -> AgentResponse:
        """Standardized error response."""
        return AgentResponse(
            response=message,
            agent_name=self.name,
            tool_calls=[],
            handover=None,
            next_agent=None,
            updated_context=None,
            confidence=confidence,
            requires_user_input=requires_user_input,
        )

    def create_order_id_request_response(self) -> AgentResponse:
        """When order ID is not found in the message or context."""
        return self.create_error_response(
            "Could you please provide your order ID? It should be in the format ORD-XXXX (for example, ORD-1234).",
            confidence=1.0,
        )

    def create_invalid_order_format_response(self, order_id: str) -> AgentResponse:
        """Response for invalid order ID format."""
        return self.create_error_response(
            f"The order ID '{order_id}' doesn't appear to be in the correct format. "
            f"Order IDs should be in the format ORD-XXXX (for example, ORD-1234). "
            f"Could you please check and provide the correct order ID?"
        )

    def create_order_not_found_response(self, order_id: str) -> AgentResponse:
        """Response for order not found."""
        return self.create_error_response(
            f"The order ID '{order_id}' doesn't exist in our system. "
            f"Could you please check and provide the correct order ID?"
        )

    def build_conversation_context(self, context: AgentContext) -> str:
        if not context.conversation_history:
            return "No previous conversation."

        recent_messages = context.conversation_history[-self.num_last_messages :]
        lines = []
        for msg in recent_messages:
            lines.append(f"{msg.role.lower()}: {msg.content}")

        return "\n".join(lines)
