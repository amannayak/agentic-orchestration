from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging

from agentic_orchestration.services.state_manager import state_manager
from agentic_orchestration.services.data_model import AgentMessage
from agentic_orchestration.agents.orchestration import OrchestrationAgent
from agentic_orchestration.agents.tracking_order import TrackingAgent
from agentic_orchestration.agents.cancel_order import CancellationAgent
from agentic_orchestration.agents.product_info import ProductInfoAgent
from agentic_orchestration.services.rag import rag_service
from agentic_orchestration.utils.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="E-commerce Agentic System")


@app.on_event("startup")
async def startup_event():
    logger.info("Starting up...")
    try:
        if settings.rag.run_ingestion:
            logger.info("Indexing knowledge base...")
            await rag_service.index_knowledge_base()
            logger.info("Knowledge base indexed successfully.")
        else:
            logger.info("Knowledge base ingestion skipped.")
    except Exception as e:
        logger.error(f"Failed to index knowledge base: {e}")


tracking_agent = TrackingAgent()
cancellation_agent = CancellationAgent()
product_info_agent = ProductInfoAgent()

specialist_agents = {
    "TrackingAgent": tracking_agent,
    "CancellationAgent": cancellation_agent,
    "ProductInfoAgent": product_info_agent,
}

orchestrator = OrchestrationAgent(specialist_agents=specialist_agents)


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
    agent: str
    tool_calls: List[Dict[str, Any]]
    handover: Optional[str] = None


@app.get("/")
async def root():
    return {"message": "E-commerce Agentic System is running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    session_id = request.session_id
    user_message_content = request.message
    logger.info(f"Received message for session {session_id}: {user_message_content}")
    context = state_manager.get_session(session_id)
    user_message = AgentMessage(content=user_message_content, role="user")
    state_manager.add_message(session_id, user_message)

    try:
        agent_response = await orchestrator.process(user_message, context)

        assistant_message = AgentMessage(
            content=agent_response.response,
            role="assistant",
            metadata={
                "agent": agent_response.agent_name,
                "confidence": agent_response.confidence,
            },
        )
        state_manager.add_message(session_id, assistant_message)

        if agent_response.updated_context:
            # TODO: Update Context if needed
            # Merge updates
            # (keeping Simple merge for now, should be more sophisticated)
            pass

        tool_calls_formatted = [
            {"tool": tc.tool_name, "input": tc.input_data, "result": tc.result}
            for tc in agent_response.tool_calls
        ]

        return ChatResponse(
            response=agent_response.response,
            agent=agent_response.agent_name,
            tool_calls=tool_calls_formatted,
            handover=agent_response.handover,
        )

    except Exception as e:
        logger.exception("Error processing request")
        raise HTTPException(status_code=500, detail=str(e))
