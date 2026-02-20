from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class SessionData:
    session_id: str
    created_at: datetime = field(default_factory=datetime.now)
    resume_text: Optional[str] = None
    jd_text: Optional[str] = None
    parsed_resume: Optional[dict] = None
    match_analysis: Optional[dict] = None
    conversation_history: List[dict] = field(default_factory=list)
    status: str = "pending"  # pending | processing | ready | error
    error: Optional[str] = None


class SessionStore:
    def __init__(self):
        self._sessions: dict[str, SessionData] = {}

    def create(self, session_id: str) -> SessionData:
        session = SessionData(session_id=session_id)
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Optional[SessionData]:
        return self._sessions.get(session_id)

    def update(self, session_id: str, **kwargs) -> Optional[SessionData]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        for key, value in kwargs.items():
            setattr(session, key, value)
        return session

    def add_message(self, session_id: str, role: str, content: str):
        session = self._sessions.get(session_id)
        if session:
            session.conversation_history.append({"role": role, "content": content})

    def delete(self, session_id: str):
        self._sessions.pop(session_id, None)


# Singleton
session_store = SessionStore()
