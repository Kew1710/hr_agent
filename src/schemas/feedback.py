"""Схемы для финального отчёта"""

from pydantic.dataclasses import dataclass
from typing import Literal
from .agents import KnowledgeGap, RoadmapItem


@dataclass
class SummaryReport:
    """Итоговый отчёт по интервью"""
    # А. Вердикт
    grade: Literal["Junior", "Middle", "Senior"]
    hiring_recommendation: Literal["Hire", "No Hire", "Strong Hire"]
    confidence_score: int  # 0-100%
    
    # Б. Hard Skills
    confirmed_skills: list[str]  # Темы с точными ответами
    knowledge_gaps: list[KnowledgeGap]  # С правильными ответами!
    
    # В. Soft Skills
    clarity: float
    honesty: float
    engagement: float
    soft_skills_notes: str
    
    # Г. Roadmap
    roadmap: list[RoadmapItem]
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.confirmed_skills is None:
            self.confirmed_skills = []
        if self.knowledge_gaps is None:
            self.knowledge_gaps = []
        if self.roadmap is None:
            self.roadmap = []
    
    def format_text(self) -> str:
        """Форматирование отчёта в текстовый вид"""
        lines = [
            "=== ИТОГИ ИНТЕРВЬЮ ===\n",
            f"Вердикт: {self.grade}",
            f"Рекомендация: {self.hiring_recommendation}",
            f"Уверенность: {self.confidence_score}%\n",
            "--- Hard Skills ---",
            "✅ Подтверждённые навыки:",
        ]
        
        for skill in self.confirmed_skills:
            lines.append(f"  - {skill}")
        
        lines.append("\n❌ Пробелы в знаниях:")
        for gap in self.knowledge_gaps:
            lines.append(f"  - {gap.topic}")
            lines.append(f"    Ваш ответ: \"{gap.candidate_answer}\"")
            lines.append(f"    Правильно: \"{gap.correct_answer}\"")
            lines.append(f"    Подробнее: {gap.doc_reference}\n")
        
        lines.extend([
            "--- Soft Skills ---",
            f"Ясность изложения: {self.clarity * 10:.1f}/10",
            f"Честность: {self.honesty * 10:.1f}/10",
            f"Вовлечённость: {self.engagement * 10:.1f}/10",
            f"\n{self.soft_skills_notes}\n",
            "--- Рекомендации по развитию ---",
        ])
        
        for i, item in enumerate(self.roadmap, 1):
            priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}[item.priority]
            lines.append(f"{i}. [{priority_emoji} {item.priority.upper()}] {item.topic}")
            lines.append(f"   {item.description}")
            for link in item.doc_links:
                lines.append(f"   - {link}")
            lines.append("")
        
        return "\n".join(lines)

