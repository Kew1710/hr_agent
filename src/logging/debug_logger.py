"""Debug Logger - детальный лог работы агентов для отладки"""

import json
from pathlib import Path
from typing import Optional

from ..schemas.logging import DebugLogEntry


class DebugLogger:
    """Детальный лог работы системы для отладки"""
    
    def __init__(self, logs_dir: str = "logs/debug"):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self._current_session: Optional[str] = None
        self._entries: list[DebugLogEntry] = []
    
    def start_session(self, session_id: str) -> None:
        self._current_session = session_id
        self._entries = []
    
    def log_turn(self, entry: DebugLogEntry) -> None:
        self._entries.append(entry)
        if self._current_session:
            self._save()
    
    def _save(self) -> None:
        if not self._current_session:
            return
        
        file_path = self.logs_dir / f"{self._current_session}_debug.json"
        data = {
            "session_id": self._current_session,
            "entries": [
                {
                    "step": entry.step,
                    "timestamp": entry.timestamp,
                    "user_input": entry.user_input,
                    "agent_calls": entry.agent_calls,
                    "internal_monologue": entry.internal_monologue,
                    "orchestrator_decision": entry.orchestrator_decision,
                    "assistant_response": entry.assistant_response,
                }
                for entry in self._entries
            ]
        }
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get_entries(self) -> list[DebugLogEntry]:
        return self._entries.copy()
