"""Схемы для логирования"""

from pydantic.dataclasses import dataclass
from typing import Optional, Any


@dataclass
class DebugLogEntry:
    """Запись в debug лог"""
    step: int
    timestamp: str
    user_input: str
    agent_calls: list[dict]  # [{agent, input, output, duration}]
    internal_monologue: dict[str, str]  # {agent_name: verdict}
    orchestrator_decision: str
    assistant_response: str
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.agent_calls is None:
            self.agent_calls = []
        if self.internal_monologue is None:
            self.internal_monologue = {}


@dataclass
class SubmissionTurn:
    """Один ход в submission логе (формат ТЗ)"""
    turn_id: int
    agent_visible_message: str  # Ответ интервьюера
    user_message: str           # Ввод кандидата
    internal_thoughts: str      # "[Moderator]: ... [Expert]: ..."


@dataclass
class SubmissionLog:
    """Полный submission лог (формат ТЗ)"""
    participant_name: str
    turns: list[SubmissionTurn]
    final_feedback: str  # SummaryReport в текстовом виде
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.turns is None:
            self.turns = []

