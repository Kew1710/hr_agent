"""ModeratorAgent - проверка валидности ввода"""

from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import ModeratorVerdict


STOP_COMMANDS = [
    "стоп", "стоп игра", "стоп интервью", "завершить", "хватит",
    "enough", "stop", "stop interview", "finish", "end"
]


class ModeratorAgent(BaseAgent):
    """Фильтрация оффтопа, детекция stop-команды, обработка вопросов кандидата"""
    
    name = "moderator"
    output_schema = ModeratorVerdict
    
    def __init__(self, llm):
        super().__init__(llm, "src/prompts/moderator.txt")
    
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        user_input = state.last_user_input.lower().strip()
        
        # Быстрая проверка на stop-команду
        is_stop = any(cmd in user_input for cmd in STOP_COMMANDS)
        if is_stop:
            verdict = ModeratorVerdict(
                is_valid=False,
                issue_type="stop_command",
                redirect_message="Завершение интервью",
            )
            return AgentResponse(
                agent_name=self.name,
                verdict="Stop command detected",
                structured_output=verdict,
            )
        
        prompt = self._build_prompt(state, context)
        verdict = self._invoke_structured(prompt)
        
        # Постобработка: сохраняем текст вопроса если LLM не определил
        if verdict.issue_type in ("candidate_question", "dialogue_question") and not verdict.candidate_question_text:
            verdict.candidate_question_text = state.last_user_input
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Valid: {verdict.is_valid}, Issue: {verdict.issue_type}",
            structured_output=verdict,
        )
