"""Схемы для иерархической памяти"""

from pydantic.dataclasses import dataclass
from typing import Literal, Optional, Any


@dataclass
class MemoryLevel:
    """Базовый уровень памяти"""
    level: Literal["L1", "L2", "L3"]


@dataclass
class TopicSummary:
    """Сжатый итог по теме (L2)"""
    topic: str
    summary: str
    key_points: list[str]
    errors: list[str]
    doc_references: list[str]
    complexity_reached: Literal["L1", "L2", "L3", "L4"]
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.key_points is None:
            self.key_points = []
        if self.errors is None:
            self.errors = []
        if self.doc_references is None:
            self.doc_references = []


@dataclass
class GlobalProfile:
    """Глобальный профиль кандидата (L3)"""
    estimated_grade: Literal["Junior", "Middle", "Senior"]
    overall_progress: float  # 0.0-1.0
    topics_covered: list[str]
    topics_remaining: list[str]
    confirmed_skills: list[str]
    knowledge_gaps: list[str]
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.topics_covered is None:
            self.topics_covered = []
        if self.topics_remaining is None:
            self.topics_remaining = []
        if self.confirmed_skills is None:
            self.confirmed_skills = []
        if self.knowledge_gaps is None:
            self.knowledge_gaps = []

