"""InterviewerAgent - финальная упаковка ответа + Role Reversal"""

from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import InterviewerResponse


class InterviewerAgent(BaseAgent):
    """Генерация финального ответа кандидату"""
    
    name = "interviewer"
    output_schema = InterviewerResponse
    
    def __init__(self, llm):
        super().__init__(llm, "src/prompts/interviewer.txt")
    
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        mode = context.get("mode", "normal")
        question = context.get("question", "")
        candidate_question = context.get("candidate_question")
        
        prompt_context = {
            **context,
            "mode": mode,
            "question": question,
            "candidate_question": candidate_question or "",
            "comment": self._generate_comment(context),
            "candidate_admitted_ignorance": context.get("candidate_admitted_ignorance", False),
            "correct_answer": context.get("correct_answer", ""),
            "all_questions": context.get("all_questions", ""),
            "dialogue_answer_from_strategist": context.get("dialogue_answer_from_strategist", ""),
        }
        
        prompt = self._build_prompt(state, prompt_context)
        response = self._invoke_structured(prompt)
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Mode: {response.mode}, Message length: {len(response.message)}",
            structured_output=response,
        )
    
    def _generate_comment(self, context: dict) -> str:
        """Генерация комментария к ответу кандидата на основе вердиктов"""
        expert_verdict = context.get("expert_verdict")
        analyst_verdict = context.get("analyst_verdict")
        
        comment_parts = []
        
        if expert_verdict and hasattr(expert_verdict, "factual_accuracy"):
            if expert_verdict.factual_accuracy >= 0.8:
                comment_parts.append("Отличный ответ!")
            elif expert_verdict.factual_accuracy >= 0.6:
                comment_parts.append("Хороший ответ, но есть неточности.")
            else:
                comment_parts.append("Ответ требует уточнения.")
        
        if analyst_verdict and hasattr(analyst_verdict, "clarity") and analyst_verdict.clarity >= 0.8:
            comment_parts.append("Очень понятное изложение.")
        
        return " ".join(comment_parts) if comment_parts else ""
