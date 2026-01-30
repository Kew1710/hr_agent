"""Verdict схемы для каждого агента"""

from pydantic.dataclasses import dataclass
from typing import Literal, Optional, Any


@dataclass
class ModeratorVerdict:
    """Вердикт ModeratorAgent"""
    is_valid: bool
    issue_type: Optional[Literal[
        "offtopic",           # Попытка сменить тему
        "role_hack",          # Попытка "взломать" роль
        "inappropriate",      # Неуместный контент
        "candidate_question", # Кандидат задал вопрос (Role Reversal)
        "stop_command",       # Команда завершения ("стоп игра")
        "technical_issue",    # Жалоба на техническую ошибку системы
        "dialogue_question"   # Вопрос о ходе диалога
    ]] = None
    redirect_message: Optional[str] = None
    candidate_question_text: Optional[str] = None  # Текст вопроса кандидата


@dataclass
class ExpertAnswerVerdict:
    """Вердикт ExpertAgent при проверке ответа кандидата"""
    factual_accuracy: float  # 0.0-1.0
    complexity_demonstrated: Literal["L1", "L2", "L3", "L4"]
    errors: list[str]
    missing_points: list[str]
    doc_references: list[str]  # URLs из DevDocs
    
    # Правильный ответ (если кандидат ошибся)
    correct_answer: Optional[str] = None  # Из DevDocs
    
    # Детекция галлюцинаций (Hallucination Test)
    is_hallucination: bool = False  # Кандидат уверенно врёт о фактах
    hallucination_details: Optional[str] = None  # "Python 4.0 не существует"
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.errors is None:
            self.errors = []
        if self.missing_points is None:
            self.missing_points = []
        if self.doc_references is None:
            self.doc_references = []


@dataclass
class ExpertQuestionValidation:
    """Валидация вопроса через ExpertAgent"""
    is_answerable: bool  # Есть ли ответ в DevDocs
    doc_references: list[str]  # Найденные источники
    suggested_correction: Optional[str] = None  # Если вопрос некорректен
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.doc_references is None:
            self.doc_references = []


@dataclass
class AnalystVerdict:
    """Вердикт AnalystAgent - ТОЛЬКО Soft Skills"""
    # Clarity - насколько понятно излагает мысли (по ТЗ)
    clarity: float  # 0.0-1.0
    
    # Honesty - попытки выкрутиться/соврать vs честное признание (по ТЗ)
    honesty: float  # 0.0-1.0
    honesty_flags: list[str]  # ["уклончивый ответ", "попытка сменить тему"]
    
    # Engagement - встречные вопросы от кандидата (по ТЗ)
    engagement: float  # 0.0-1.0
    candidate_questions: list[str]  # Вопросы, которые задал кандидат
    
    # Дополнительно
    confidence_level: float  # 0.0-1.0 - уверенность в ответе
    structure: float  # 0.0-1.0 - структурированность изложения
    communication_notes: str  # Заметки о коммуникации
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.honesty_flags is None:
            self.honesty_flags = []
        if self.candidate_questions is None:
            self.candidate_questions = []


@dataclass
class StrategistDecision:
    """Решение StrategistAgent - управление + генерация вопросов"""
    # Управление ходом (обязательные поля без default)
    action: Literal["continue", "deepen", "change_topic", "finish"]
    next_complexity: Literal["L1", "L2", "L3", "L4"]
    
    # Генерация вопроса (обязательные поля без default)
    generated_question: str
    question_topic: str
    question_rationale: str  # Почему именно этот вопрос
    requires_docs: bool  # Требуется ли проверка в DevDocs (true для синтаксиса/API, false для концепций)
    
    # Опциональные поля (с default значениями - должны идти после обязательных)
    next_topic: Optional[str] = None
    
    # При инициализации (phase=init)
    parsed_candidate_name: Optional[str] = None
    parsed_claimed_level: Optional[Literal["junior", "middle", "senior"]] = None
    parsed_stack: Optional[list[str]] = None
    
    # Для режима dialogue_answer (обязательное поле с default)
    dialogue_response: str = ""  # Ответ на вопрос о диалоге
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.parsed_stack is None:
            self.parsed_stack = []


@dataclass
class InterviewerResponse:
    """Ответ InterviewerAgent"""
    message: str  # Финальный текст для кандидата
    mode: Literal["normal", "role_reversal", "greeting", "redirect", "dialogue_answer", "recovery"]
    
    # При role_reversal
    answered_candidate_question: Optional[str] = None


@dataclass
class KnowledgeGap:
    """Пробел в знаниях с правильным ответом"""
    topic: str
    question_asked: str
    candidate_answer: str
    correct_answer: str  # Из DevDocs (сохранён Expert)
    doc_reference: str   # URL на документацию


@dataclass
class RoadmapItem:
    """Элемент roadmap для кандидата"""
    topic: str
    priority: Literal["high", "medium", "low"]
    description: str
    doc_links: list[str]  # Ссылки из DevDocs
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.doc_links is None:
            self.doc_links = []


@dataclass
class HiringDecision:
    """Финальное решение HiringManagerAgent"""
    # А. Вердикт (по ТЗ)
    grade: Literal["Junior", "Middle", "Senior"]
    hiring_recommendation: Literal["Hire", "No Hire", "Strong Hire"]
    confidence_score: int  # 0-100%
    
    # Б. Анализ Hard Skills (по ТЗ)
    confirmed_skills: list[str]  # Темы с точными ответами
    knowledge_gaps: list[KnowledgeGap]  # Темы с ошибками
    
    # В. Анализ Soft Skills (по ТЗ)
    clarity_score: float
    honesty_score: float
    engagement_score: float
    soft_skills_summary: str
    
    # Г. Персональный Roadmap (по ТЗ)
    roadmap: list[RoadmapItem]
    
    def __post_init__(self):
        """Инициализация списков если они None"""
        if self.confirmed_skills is None:
            self.confirmed_skills = []
        if self.knowledge_gaps is None:
            self.knowledge_gaps = []
        if self.roadmap is None:
            self.roadmap = []


@dataclass
class OrchestratorDecision:
    """Решение OrchestratorAgent - кого вызвать следующим"""
    next_agent: Literal["moderator", "expert", "analyst", "strategist", "interviewer", "hiring_manager", "done"]
    reasoning: str  # Почему именно этот агент
    agent_mode: Optional[str] = None  # "check_answer", "validate_question", "greeting", etc.
    is_final_response: bool = False  # Пора отвечать кандидату?

