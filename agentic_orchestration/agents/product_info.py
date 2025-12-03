from agentic_orchestration.agents.base import BaseAgent
from agentic_orchestration.services.rag import rag_service
from agentic_orchestration.services.llm import llm_service
from agentic_orchestration.services.data_model import (
    AgentContext,
    AgentResponse,
    AgentMessage,
    ToolCall,
)
import logging
from agentic_orchestration.services.data_model import ProductQueryResult
from agentic_orchestration.utils.config import settings

logger = logging.getLogger(__name__)


class ProductInfoAgent(BaseAgent):
    def __init__(self):
        super().__init__("ProductInfoAgent")
        self.num_last_messages = settings.agent.chat_history_length

    async def process(
        self, message: AgentMessage, context: AgentContext
    ) -> AgentResponse:
        tool_calls = []
        query = message.content

        self.log_action("product_query_received", {"query": query})

        try:
            retrieved_docs = await rag_service.search_knowledge_base(query=query)

            tool_calls.append(
                ToolCall(
                    tool_name="RAG_retrieve",
                    input_data={"query": query},
                    result={
                        "num_results": len(retrieved_docs),
                        "documents": [
                            {
                                "id": doc["id"],
                                "text": doc["text"][:100] + "...",
                                "score": float(doc["score"]),
                                "metadata": doc["metadata"],
                            }
                            for doc in retrieved_docs
                        ],
                    },
                    success=True,
                    error=None,
                )
            )

            if not retrieved_docs:
                self.log_action("no_results_found", {"query": query})
                return self.create_error_response(
                    "I couldn't find any information matching your query. "
                    "Could you please rephrase your question or ask about our products, policies, or features?",
                    confidence=0.0,
                    requires_user_input=True,
                )

            response_text = await self._generate_llm_response(
                query, retrieved_docs, context
            )

            self.log_action(
                "response_generated",
                {
                    "query": query,
                    "num_sources": len(retrieved_docs),
                    "avg_score": sum(d["score"] for d in retrieved_docs)
                    / len(retrieved_docs),
                },
            )

            return AgentResponse(
                response=response_text,
                agent_name=self.name,
                tool_calls=tool_calls,
                confidence=1.0,
                requires_user_input=False,
            )

        except Exception as e:
            self.logger.exception("Error in ProductInfoAgent")
            tool_calls.append(
                ToolCall(
                    tool_name="RAG_retrieve",
                    input_data={"query": query},
                    result=None,
                    success=False,
                    error=str(e),
                )
            )
            return self.create_error_response(
                "I encountered an error while searching for information. Please try again or contact support.",
                confidence=0.0,
                requires_user_input=True,
            )

    async def _generate_llm_response(
        self, query: str, retrieved_docs: list, context: AgentContext
    ) -> str:
        context_parts = []
        for i, doc in enumerate(retrieved_docs, 1):
            context_parts.append(f"[Source {i}]")
            context_parts.append(doc["text"])
            if "metadata" in doc:
                meta = doc["metadata"]
                if "price" in meta:
                    context_parts.append(f"Price: {meta['price']}")
            context_parts.append("")

        context_text = "\n".join(context_parts)

        conversation_history = []
        if context.conversation_history:
            recent_messages = context.conversation_history[-self.num_last_messages :]
            for msg in recent_messages:
                if msg.role == "user":
                    conversation_history.append(f"User: {msg.content}")
                elif msg.role == "assistant":
                    conversation_history.append(f"Assistant: {msg.content}")

        conversation_context = (
            "\n".join(conversation_history)
            if conversation_history
            else "No previous conversation."
        )

        try:
            system_prompt, user_prompt = llm_service.get_prompt("product_inquiry")

            response = await llm_service.llm_response(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": user_prompt.format(
                            query=query,
                            context_text=context_text,
                            conversation_history=conversation_context,
                        ),
                    },
                ],
                response_model=ProductQueryResult,
            )

            return response.answer

        except Exception as e:
            error_message = "Sorry, I'm having trouble generating a response. Please rephrase your question or contact support."
            self.logger.warning(f"Failed to generate LLM response: {e}")
            return error_message
