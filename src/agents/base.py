"""Базовый класс агента"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from ..schemas.state import InterviewState, AgentResponse
from ..services.llm import LLMService


def load_prompt(prompt_path: str) -> str:
    """Загрузка промпта из файла"""
    path = Path(prompt_path)
    if not path.exists():
        path = Path("src/prompts") / path.name
        if not path.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


class BaseAgent(ABC):
    """Базовый класс агента с LangGraph structured output"""
    
    name: str
    output_schema: type
    
    def __init__(self, llm: LLMService, prompt_path: str):
        self.llm = llm
        self.prompt_template = load_prompt(prompt_path)
        self._structured_llm = llm.with_structured_output(self.output_schema)
    
    @abstractmethod
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        """Обрабатывает запрос и возвращает структурированный ответ"""
        pass
    
    def _build_prompt(self, state: InterviewState, context: dict) -> str:
        """Формирует промпт с контекстом"""
        prompt_vars = {
            "user_input": state.last_user_input,
            "topic": state.current_topic,
            "level": state.complexity_level,
            "candidate_name": state.candidate_name or "Кандидат",
            "current_step": state.current_step,
            "phase": state.phase,
        }
        prompt_vars.update(context)
        
        try:
            return self.prompt_template.format(**prompt_vars)
        except KeyError as e:
            missing_key = str(e).strip("'")
            prompt_vars[missing_key] = ""
            return self.prompt_template.format(**prompt_vars)
    
    def _invoke_structured(self, prompt: str) -> Any:
        """Вызов LLM с structured output"""
        result = self._structured_llm.invoke(prompt)
        # GigaChat может вернуть dict вместо Pydantic объекта
        if isinstance(result, dict):
            return self.output_schema(**result)
        return result
