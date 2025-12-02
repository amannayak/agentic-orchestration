from agentic_orchestration.agents.base import BaseAgent
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    IntentClassification,
)
import json
from agentic_orchestration.services.llm import llm_service
from agentic_orchestration.utils.config import settings
from typing import Dict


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
            return self._create_error_response(
                "I'm having trouble understanding your request. Could you please rephrase it?"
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
            return self._create_fallback_response()

        specialist = self.specialist_agents[specialist_name]

        try:
            specialist_response = await specialist.process(message, context)
        except Exception as e:
            self.logger.error("Specialist agent %s failed: %s", specialist_name, str(e))
            return self._create_error_response(
                "I encountered an error processing your request. Please try again or contact support."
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

        return specialist_response

    async def _classify_intent(
        self, message: AgentMessage, context: AgentContext
    ) -> IntentClassification:
        converstation_context = self._build_conversation_context(context)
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

    def _build_conversation_context(self, context: AgentContext) -> str:
        if not context.conversation_history:
            return "No previous conversation."

        recent_messages = context.conversation_history[
            -settings.agent.chat_history_length :
        ]
        lines = []
        for msg in recent_messages:
            lines.append(f"{msg.role.lower()}: {msg.content}")

        return "\n".join(lines)

    def _update_context(
        self, context: AgentContext, intent_analysis: IntentClassification
    ):
        for k, v in intent_analysis.entities.items():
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

    def _create_fallback_response(self) -> AgentResponse:
        return AgentResponse(
            response="I'm not sure how to help with that. I can assist you with:\n\n• Cancelling orders\n• Tracking orders\n• Answering product questions\n\nWhat would you like help with?",
            agent_name=self.name,
            tool_calls=[],
            confidence=0.0,
            requires_user_input=True,
        )

    def _create_error_response(self, message: str) -> AgentResponse:
        return AgentResponse(
            response=message,
            agent_name=self.name,
            tool_calls=[],
            confidence=0.0,
            requires_user_input=True,
        )
