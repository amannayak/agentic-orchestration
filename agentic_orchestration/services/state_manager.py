from typing import Dict, Any
from agentic_orchestration.services.data_model import AgentContext, AgentMessage


class StateManager:
    def __init__(self):
        self._sessions: Dict[str, AgentContext] = {}

    def get_session(self, session_id: str) -> AgentContext:
        if session_id not in self._sessions:
            self._sessions[session_id] = AgentContext(session_id=session_id)
        return self._sessions[session_id]

    def update_session(self, session_id: str, context: AgentContext):
        self._sessions[session_id] = context

    def add_message(self, session_id: str, message: AgentMessage):
        session = self.get_session(session_id)
        session.conversation_history.append(message)
        self.update_session(session_id, session)

    def set_current_intent(self, session_id: str, intent: str):
        session = self.get_session(session_id)
        session.current_intent = intent
        self.update_session(session_id, session)

    def update_extracted_entities(self, session_id: str, entities: Dict[str, Any]):
        session = self.get_session(session_id)
        session.extracted_entities.update(entities)
        self.update_session(session_id, session)


state_manager = StateManager()
