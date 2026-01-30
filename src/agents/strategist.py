"""StrategistAgent - управление ходом интервью + генерация вопросов"""

from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import StrategistDecision


class StrategistAgent(BaseAgent):
    """Управление ходом интервью и генерация вопросов"""
    
    name = "strategist"
    output_schema = StrategistDecision
    
    def __init__(self, llm):
        super().__init__(llm, "src/prompts/strategist.txt")
    
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        memory_context = context.get("memory_context", {})
        asked_questions = memory_context.get("asked_questions", [])
        covered_topics = memory_context.get("covered_topics", [])
        mode = context.get("mode", "normal")
        
        if mode == "dialogue_answer":
            # Для dialogue_answer передаём списки как строку для доступа к элементам
            prompt_context = {
                **context,
                "asked_questions": str(asked_questions[-10:]),
                "covered_topics": str(covered_topics),
                "expert_verdict": "N/A",
                "analyst_verdict": "N/A",
                "dialogue_question": context.get("dialogue_question", ""),
                "mode": mode,
            }
        else:
            prompt_context = {
                **context,
                "asked_questions": "\n".join(asked_questions[-10:]),
                "covered_topics": ", ".join(covered_topics),
                "expert_verdict": str(context.get("expert_verdict", "N/A")),
                "analyst_verdict": str(context.get("analyst_verdict", "N/A")),
                "dialogue_question": context.get("dialogue_question", ""),
                "mode": mode,
            }
        
        prompt = self._build_prompt(state, prompt_context)
        decision = self._invoke_structured(prompt)
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Action: {decision.action}, Next: {decision.next_complexity}, Question: {decision.generated_question[:50]}...",
            structured_output=decision,
        )
