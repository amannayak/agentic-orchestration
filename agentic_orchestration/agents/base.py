from abc import ABC, abstractmethod
from typing import Dict, Any
import logging
from datetime import datetime
from agentic_orchestration.services.data_model import (
    AgentMessage,
    AgentContext,
    AgentResponse,
)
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

    def get_order_id(self, message_content: str, context: AgentContext) -> str:
        order_id = self.extract_order_id(message_content)
        if not order_id and "order_id" in context.extracted_entities:
            order_id = context.extracted_entities["order_id"]

        if not order_id:
            return None

        return order_id
