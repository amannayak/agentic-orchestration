from agentic_orchestration.agents.base import BaseAgent
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    IntentClassification,
    Entities,
)
import json
from agentic_orchestration.services.llm import llm_service
from typing import Dict
from agentic_orchestration.services.data_model import ProductQueryResult


class OrchestrationAgent(BaseAgent):
    def __init__(self, specialist_agents: Dict[str, BaseAgent]):
        super().__init__("OrchestrationAgent")
        self.specialist_agents = specialist_agents

    async def process(
        self, message: AgentMessage, context: AgentContext
    ) -> AgentResponse:
        self.log_action(
            "received_message",
            {
                "session_id": context.session_id,
                "message_length": len(message.content),
                "role": message.role,
            },
        )
        try:
            intent_analysis = await self._classify_intent(message, context)
        except Exception as e:
            self.logger.error("Error classifying intent: %s", str(e))
            return self.create_error_response(
                """I am having trouble understanding your request. Could you please rephrase it? I can assist you with:\n\n• Cancelling orders\n• Tracking orders\n• Product information\n\nWhat would you like help with?""",
                confidence=0.0,
                requires_user_input=True,
            )
        self.log_action(
            "intent_classified",
            {
                "intent": intent_analysis.intent,
                "specialist": intent_analysis.specialist_agent,
                "confidence": intent_analysis.confidence,
            },
        )

        context = self._update_context(context, intent_analysis)
        specialist_name = intent_analysis.specialist_agent
        if (
            specialist_name == "OrchestratorAgent"
            or specialist_name not in self.specialist_agents
        ):
            response_text = await self._generate_general_response(message.content)
            return AgentResponse(
                response=response_text,
                agent_name=self.name,
                tool_calls=[],
                confidence=1.0,
                requires_user_input=True,
                updated_context=context,
            )

        specialist = self.specialist_agents[specialist_name]

        try:
            specialist_response = await specialist.process(message, context)
        except Exception as e:
            self.logger.error("Specialist agent %s failed: %s", specialist_name, str(e))
            return self.create_error_response(
                "I encountered an error processing your request. Please try again or contact support.",
                confidence=0.0,
                requires_user_input=True,
            )

        specialist_response.handover = f"{self.name} → {specialist_name}"

        self.log_action(
            "routing_completed",
            {
                "specialist": specialist_name,
                "intent": intent_analysis.intent,
                "tool_calls": len(specialist_response.tool_calls),
                "confidence": specialist_response.confidence,
            },
        )

        # Ensure context updates are passed through
        if not specialist_response.updated_context:
            specialist_response.updated_context = context
        else:
            # Merge orchestrator updates (intent) with specialist updates (entities)
            specialist_response.updated_context.current_intent = context.current_intent
            specialist_response.updated_context.extracted_entities.update(
                context.extracted_entities
            )

        return specialist_response

    async def _classify_intent(
        self, message: AgentMessage, context: AgentContext
    ) -> IntentClassification:
        try:
            converstation_context = self.build_conversation_context(context)
            system, user = llm_service.get_prompt("intent_classification")

            intent_classification = await llm_service.llm_response(
                messages=[
                    {
                        "role": "system",
                        "content": system.format(
                            context_entities=json.dumps(
                                context.extracted_entities, indent=2
                            )
                        ),
                    },
                    {
                        "role": "user",
                        "content": user.format(
                            conversation_context=converstation_context,
                            current_message=message.content,
                        ),
                    },
                ],
                response_model=IntentClassification,
            )
            return intent_classification
        except Exception as e:
            self.logger.warning(
                f"LLM classification failed, falling back to heuristics: {e}"
            )
            return self._heuristic_intent_classification(message, context)

    def _heuristic_intent_classification(
        self, message: AgentMessage, context: AgentContext
    ) -> IntentClassification:
        text = message.content.lower()

        # Extract entities (simple regex)
        order_id = self.extract_order_id(message.content)
        product_id = self.extract_product_id(message.content)

        entities = Entities(
            order_id=order_id,
            product_id=product_id,
            product_name=None,
        )

        if "cancel" in text:
            return IntentClassification(
                intent="cancel_order",
                specialist_agent="CancellationAgent",
                entities=entities,
                reasoning="Heuristic: 'cancel' keyword found",
                confidence=0.8,
                context_resolution=None,
            )
        elif any(
            x in text for x in ["track", "where", "status", "delivery", "arriving"]
        ):
            return IntentClassification(
                intent="track_order",
                specialist_agent="TrackingAgent",
                entities=entities,
                reasoning="Heuristic: tracking keywords found",
                confidence=0.8,
                context_resolution=None,
            )
        elif any(
            x in text
            for x in [
                "product",
                "return",
                "info",
                "price",
                "cost",
                "how much",
                "what is",
                "about",
                "find",
                "search",
            ]
        ):
            return IntentClassification(
                intent="product_inquiry",
                specialist_agent="ProductInfoAgent",
                entities=entities,
                reasoning="Heuristic: product keywords found",
                confidence=0.8,
                context_resolution=None,
            )
        else:
            return IntentClassification(
                intent="general_inquiry",
                specialist_agent="OrchestratorAgent",
                entities=entities,
                reasoning="Heuristic: no specific keywords found",
                confidence=0.5,
                context_resolution=None,
            )

    def _update_context(
        self, context: AgentContext, intent_analysis: IntentClassification
    ):
        entities_dict = intent_analysis.entities.model_dump()
        for k, v in entities_dict.items():
            if v:
                context.extracted_entities[k] = v

        if intent_analysis.context_resolution:
            for k, v in intent_analysis.context_resolution.items():
                context.extracted_entities[k] = v
                self.log_action(
                    "context_resolved",
                    {
                        "entity": k,
                        "resolved": v,
                        "session_id": context.session_id,
                    },
                )
        context.current_intent = intent_analysis.intent
        self.log_action(
            "intent_classified",
            {
                "intent": intent_analysis.intent,
                "session_id": context.session_id,
            },
        )
        return context

    async def _generate_general_response(self, query: str) -> str:
        """Generates a polite fallback response using LLM."""
        try:
            system_prompt, user_prompt = llm_service.get_prompt("general_inquiry")

            response = await llm_service.llm_response(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt.format(query=query)},
                ],
                response_model=ProductQueryResult,
            )
            return response.answer

        except Exception as e:
            self.logger.error(f"Error generating general response: {e}")
            return (
                "I can currently assist you with **tracking orders**, **cancelling orders**, and **product information**.\n\n"
                "For placing new orders or other requests, please visit our website or contact customer support."
            )
