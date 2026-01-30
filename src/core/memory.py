"""Иерархическая память (Hierarchical RAG) L1-L3"""

from typing import Optional, Any
from datetime import datetime

from ..schemas.memory import TopicSummary, GlobalProfile
from ..schemas.state import TopicResult


class HierarchicalMemory:
    """Иерархическая память с уровнями L1-L3"""
    
    def __init__(self):
        """Инициализация памяти"""
        # L1: Operational - последние 3-5 реплик
        self._l1_exchanges: list[dict] = []
        self._l1_max_size = 5
        
        # L1: Заданные вопросы (для проверки дублирования)
        self._asked_questions: list[str] = []
        
        # L2: Topic Summary - сжатые итоги по темам
        self._l2_topics: dict[str, TopicSummary] = {}
        
        # L2: Покрытые темы
        self._covered_topics: list[str] = []
        
        # L3: Global Profile
        self._l3_profile: Optional[GlobalProfile] = None
    
    def add_exchange(self, user_input: str, assistant_response: str) -> None:
        """
        Добавление обмена в L1 (Operational)
        
        Args:
            user_input: Ввод пользователя
            assistant_response: Ответ ассистента
        """
        exchange = {
            "user_input": user_input,
            "assistant_response": assistant_response,
            "timestamp": datetime.now().isoformat(),
        }
        
        self._l1_exchanges.append(exchange)
        
        # Ограничиваем размер L1
        if len(self._l1_exchanges) > self._l1_max_size:
            self._l1_exchanges.pop(0)
    
    def add_asked_question(self, question: str) -> None:
        """
        Добавление заданного вопроса (для проверки дублирования)
        
        Args:
            question: Текст вопроса
        """
        if question not in self._asked_questions:
            self._asked_questions.append(question)
    
    def get_asked_questions(self) -> list[str]:
        """
        Получить список заданных вопросов
        
        Returns:
            Список вопросов
        """
        return self._asked_questions.copy()
    
    def add_covered_topic(self, topic: str, result: TopicResult) -> None:
        """
        Добавление пройденной темы
        
        Args:
            topic: Название темы
            result: Результат прохождения
        """
        if topic not in self._covered_topics:
            self._covered_topics.append(topic)
        
        # Обновляем L2 summary для темы
        self._update_topic_summary(topic, result)
    
    def get_covered_topics(self) -> list[str]:
        """
        Получить список пройденных тем
        
        Returns:
            Список тем
        """
        return self._covered_topics.copy()
    
    def _update_topic_summary(self, topic: str, result: TopicResult) -> None:
        """Обновление summary темы в L2"""
        if topic not in self._l2_topics:
            self._l2_topics[topic] = TopicSummary(
                topic=topic,
                summary="",
                key_points=[],
                errors=[],
                doc_references=[],
                complexity_reached=result.complexity_level,
            )
        
        summary = self._l2_topics[topic]
        
        # Обновляем ошибки
        summary.errors.extend(result.errors)
        
        # Обновляем максимальную достигнутую сложность
        complexity_order = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}
        if complexity_order[result.complexity_level] > complexity_order[summary.complexity_reached]:
            summary.complexity_reached = result.complexity_level
    
    def summarize_topic(self, topic_name: str, llm_service: Any = None) -> Optional[TopicSummary]:
        """
        Суммаризация темы (L2)
        
        Args:
            topic_name: Название темы
            llm_service: Опционально LLM для суммаризации
            
        Returns:
            TopicSummary или None если тема не найдена
        """
        if topic_name not in self._l2_topics:
            return None
        
        # Если есть LLM, можно использовать для более умной суммаризации
        # Пока возвращаем существующий summary
        return self._l2_topics[topic_name]
    
    def get_context_for_agents(self) -> dict:
        """
        Формирование контекста для агентов
        
        Returns:
            Словарь с контекстом (asked_questions, covered_topics, recent_exchanges)
        """
        return {
            "asked_questions": self._asked_questions.copy(),
            "covered_topics": self._covered_topics.copy(),
            "recent_exchanges": self._l1_exchanges[-3:],  # Последние 3 обмена
            "topic_summaries": {
                topic: {
                    "errors": summary.errors,
                    "complexity_reached": summary.complexity_reached,
                }
                for topic, summary in self._l2_topics.items()
            },
        }
    
    def update_global_profile(
        self,
        estimated_grade: str,
        overall_progress: float,
        confirmed_skills: list[str],
        knowledge_gaps: list[str],
        topics_remaining: Optional[list[str]] = None,
    ) -> None:
        """
        Обновление глобального профиля (L3)
        
        Args:
            estimated_grade: Оценочный грейд
            overall_progress: Общий прогресс 0.0-1.0
            confirmed_skills: Подтверждённые навыки
            knowledge_gaps: Пробелы в знаниях
            topics_remaining: Оставшиеся темы
        """
        if topics_remaining is None:
            topics_remaining = []
        
        self._l3_profile = GlobalProfile(
            estimated_grade=estimated_grade,
            overall_progress=overall_progress,
            topics_covered=self._covered_topics.copy(),
            topics_remaining=topics_remaining,
            confirmed_skills=confirmed_skills,
            knowledge_gaps=knowledge_gaps,
        )
    
    def get_global_profile(self) -> Optional[GlobalProfile]:
        """Получить глобальный профиль (L3)"""
        return self._l3_profile

