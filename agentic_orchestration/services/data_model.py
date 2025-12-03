from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, List, Literal
from datetime import datetime


class AgentMessage(BaseModel):
    content: str
    role: Literal["user", "assistant", "system"]
    metadata: Dict[str, Any] | None = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "content": "I want to cancel my order ORD-1234",
                "role": "user",
                "metadata": None,
                "timestamp": "2025-12-02T10:30:00.000Z",
            }
        },
    )


class AgentContext(BaseModel):
    session_id: str
    conversation_history: List[AgentMessage] = Field(default_factory=list)
    extracted_entities: Dict[str, Any] = Field(default_factory=dict)
    current_intent: str | None = None
    metadata: Dict[str, Any] | None = None

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "session_id": "abc123",
                "conversation_history": [],
                "extracted_entities": {"order_id": "ORD-1234"},
                "current_intent": "cancel_order",
                "metadata": {},
            }
        },
    )


class ToolCall(BaseModel):
    tool_name: str
    input_data: Dict[str, Any]
    result: Any
    success: bool
    error: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tool_name": "CancelOrder",
                "input_data": {"order_id": "ORD-1234"},
                "result": {"status": "cancelled", "refunded": True},
                "success": True,
                "error": None,
                "timestamp": "2025-12-02T10:30:00.000Z",
            }
        },
    )


class AgentResponse(BaseModel):
    response: str
    agent_name: str
    tool_calls: List[ToolCall]
    handover: str | None = Field(
        None,
        description="Agent handover path, e.g., 'OrchestratorAgent → CancellationAgent'",
    )
    next_agent: str | None = Field(
        None, description="Which agent should be called next, if any"
    )
    updated_context: Dict[str, Any] | None = Field(
        None, description="Context updates to persist"
    )
    confidence: float = Field(
        default=1.0, description="Confidence of the agent's response", ge=0.0, le=1.0
    )
    requires_user_input: bool = Field(
        default=False, description="Whether agent is waiting for more user input"
    )

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "response": "I've successfully cancelled order ORD-1234.",
                "agent_name": "CancellationAgent",
                "tool_calls": [],
                "handover": "OrchestratorAgent → CancellationAgent",
                "confidence": 1.0,
                "requires_user_input": False,
            }
        },
    )


class Entities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str | None = Field(description="Order ID if present")
    product_name: str | None = Field(description="Product name if present")
    product_id: str | None = Field(description="Product ID if present")


class IntentClassification(BaseModel):
    intent: Literal["cancel_order", "track_order", "product_inquiry", "general_inquiry"]
    specialist_agent: Literal[
        "CancellationAgent", "TrackingAgent", "ProductInfoAgent", "OrchestratorAgent"
    ]
    entities: Entities
    reasoning: str = Field(description="Reasoning for the classification")
    confidence: float = Field(
        description="Confidence of the classification", ge=0.0, le=1.0
    )
    context_resolution: Dict[str, str] | None = Field(
        description="Resolved references like 'that order' -> 'ORD-1234'"
    )

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "description": "Intent classification with entity extraction",
            "examples": [
                {
                    "intent": "cancel_order",
                    "specialist_agent": "CancellationAgent",
                    "entities": {
                        "order_id": "ORD-1234",
                        "product_name": None,
                        "product_id": None,
                    },
                    "reasoning": "User explicitly requested order cancellation with order ID",
                    "confidence": 0.95,
                    "context_resolution": None,
                }
            ],
        },
    )


class OrderValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    order_id: str | None
    order_exists: bool | None
    error_message: str | None
    order_data: Dict[str, Any] | None


class CancellationEligibility(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eligible: bool
    reason: str
    order_status: str | None


class CancellationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: bool
    order_id: str
    previous_status: str
    new_status: str
    message: str
    refund_amount: float | None
    refund_currency: str | None


class TrackingInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str
    status: str
    last_updated: str
    tracking_number: str | None = None
    estimated_delivery_date: str | None = None
    shipping_address: str | None = None


class ProductQueryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    sources: List[Dict[str, Any]] = Field(
        default_factory=list, description="Sources of the answer"
    )
    product_references: List[str] = Field(
        default_factory=list, description="Product IDs referenced in the answer"
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence of the answer")

