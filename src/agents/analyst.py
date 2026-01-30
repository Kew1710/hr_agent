"""AnalystAgent - Soft Skills оценка"""

from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import AnalystVerdict


class AnalystAgent(BaseAgent):
    """Оценка Soft Skills: clarity, honesty, engagement"""
    
    name = "analyst"
    output_schema = AnalystVerdict
    
    def __init__(self, llm):
        super().__init__(llm, "src/prompts/analyst.txt")
    
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        expert_verdict = context.get("expert_verdict")
        prompt_context = {
            **context,
            "expert_verdict": str(expert_verdict) if expert_verdict else "N/A",
        }
        
        prompt = self._build_prompt(state, prompt_context)
        verdict = self._invoke_structured(prompt)
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Clarity: {verdict.clarity:.2f}, Honesty: {verdict.honesty:.2f}, Engagement: {verdict.engagement:.2f}",
            structured_output=verdict,
        )
