"""InterviewState и AgentResponse - центральные модели состояния"""

from pydantic.dataclasses import dataclass
from typing import Literal, Optional, Any
from datetime import datetime


@dataclass
class TopicResult:
    """Результат прохождения темы"""
    topic: str
    complexity_level: Literal["L1", "L2", "L3", "L4"]
    factual_accuracy: float  # 0.0-1.0
    errors: list[str]
    timestamp: str
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.errors is None:
            self.errors = []


@dataclass
class InterviewState:
    """Центральное состояние интервью"""
    session_id: str
    current_step: int = 0
    
    # Фаза интервью
    phase: Literal["init", "interview", "closing"] = "init"
    
    # Данные кандидата (заполняются при init)
    candidate_name: Optional[str] = None
    claimed_level: Optional[Literal["junior", "middle", "senior"]] = None
    claimed_stack: Optional[list[str]] = None  # ["python", "backend"]
    
    # Текущее состояние интервью
    target_position: str = ""  # "Python Developer"
    current_topic: str = ""
    complexity_level: Literal["L1", "L2", "L3", "L4"] = "L2"
    topics_covered: Optional[list[TopicResult]] = None
    interview_complete: bool = False
    
    # Последний ввод пользователя (для удобства агентов)
    last_user_input: str = ""
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.claimed_stack is None:
            self.claimed_stack = []
        if self.topics_covered is None:
            self.topics_covered = []


@dataclass
class AgentResponse:
    """Унифицированный ответ агента для LangGraph"""
    agent_name: str
    verdict: str  # Краткий вердикт для внутреннего лога
    structured_output: Any  # Pydantic dataclass с деталями
    next_agent: Optional[str] = None  # Подсказка оркестратору кого вызвать

