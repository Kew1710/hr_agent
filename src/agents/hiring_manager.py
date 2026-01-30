"""HiringManagerAgent - финальный вердикт и SummaryReport"""

from typing import List, Any
from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import HiringDecision, KnowledgeGap, RoadmapItem, ExpertAnswerVerdict
from ..core.memory import HierarchicalMemory


class HiringManagerAgent(BaseAgent):
    """Агент для вынесения финального вердикта"""
    
    name = "hiring_manager"
    output_schema = HiringDecision
    
    def __init__(self, llm, memory: HierarchicalMemory):
        """
        Инициализация HiringManagerAgent
        
        Args:
            llm: LLM сервис
            memory: Иерархическая память для агрегации данных
        """
        super().__init__(llm, "src/prompts/hiring_manager.txt")
        self.memory = memory
    
    async def process(
        self,
        state: InterviewState,
        context: dict
    ) -> AgentResponse:
        """
        Генерация финального вердикта
        
        Args:
            state: Текущее состояние
            context: Контекст со всеми данными сессии
            
        Returns:
            AgentResponse с HiringDecision
        """
        # Агрегируем данные из памяти и контекста
        session_data = self._aggregate_session_data(state, context)
        
        # Формируем промпт
        prompt_context = {
            **context,
            "candidate_name": state.candidate_name or "Кандидат",
            "claimed_level": state.claimed_level or "middle",
            "demonstrated_level": session_data["demonstrated_level"],
            "average_accuracy": session_data["average_accuracy"],
            "knowledge_gaps": str(session_data["knowledge_gaps"]),
            "confirmed_skills": ", ".join(session_data["confirmed_skills"]),
            "clarity": session_data["clarity"],
            "honesty": session_data["honesty"],
            "engagement": session_data["engagement"],
        }
        
        prompt = self._build_prompt(state, prompt_context)
        
        # Вызываем LLM
        decision = self._invoke_structured(prompt)
        
        # Дополняем knowledge_gaps правильными ответами из контекста
        decision.knowledge_gaps = self._enrich_knowledge_gaps(
            decision.knowledge_gaps,
            context.get("all_expert_verdicts", [])
        )
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Grade: {decision.grade}, Recommendation: {decision.hiring_recommendation}, Confidence: {decision.confidence_score}%",
            structured_output=decision,
        )
    
    def _aggregate_session_data(self, state: InterviewState, context: dict) -> dict:
        """Агрегация данных сессии"""
        # Получаем данные из памяти
        profile = self.memory.get_global_profile()
        
        # Агрегируем из всех вердиктов
        all_expert_verdicts = context.get("all_expert_verdicts", [])
        all_analyst_verdicts = context.get("all_analyst_verdicts", [])
        
        # Фильтруем только ExpertAnswerVerdict (исключаем ExpertQuestionValidation)
        answer_verdicts = [
            v for v in all_expert_verdicts 
            if isinstance(v, ExpertAnswerVerdict)
        ]
        
        # Средняя точность
        if answer_verdicts:
            avg_accuracy = sum(
                v.factual_accuracy for v in answer_verdicts
            ) / len(answer_verdicts)
        else:
            avg_accuracy = 0.5
        
        # Определяем продемонстрированный уровень
        if answer_verdicts:
            complexity_levels = [v.complexity_demonstrated for v in answer_verdicts]
            # Берем максимальный достигнутый уровень
            level_order = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}
            max_level = max(complexity_levels, key=lambda x: level_order[x])
            demonstrated_level = max_level
        else:
            demonstrated_level = "L1"
        
        # Подтверждённые навыки
        confirmed_skills = []
        knowledge_gaps = []
        
        for verdict in answer_verdicts:
            if verdict.factual_accuracy >= 0.7:
                confirmed_skills.append(state.current_topic)
            else:
                knowledge_gaps.append({
                    "topic": state.current_topic,
                    "errors": verdict.errors,
                })
        
        # Soft Skills средние
        if all_analyst_verdicts:
            clarity = sum(v.clarity for v in all_analyst_verdicts) / len(all_analyst_verdicts)
            honesty = sum(v.honesty for v in all_analyst_verdicts) / len(all_analyst_verdicts)
            engagement = sum(v.engagement for v in all_analyst_verdicts) / len(all_analyst_verdicts)
        else:
            clarity = honesty = engagement = 0.5
        
        return {
            "average_accuracy": avg_accuracy,
            "demonstrated_level": demonstrated_level,
            "confirmed_skills": confirmed_skills,
            "knowledge_gaps": knowledge_gaps,
            "clarity": clarity,
            "honesty": honesty,
            "engagement": engagement,
        }
    
    def _enrich_knowledge_gaps(
        self,
        gaps: List[KnowledgeGap],
        expert_verdicts: List
    ) -> List[KnowledgeGap]:
        """Дополнение knowledge_gaps правильными ответами"""
        enriched = []
        
        # Фильтруем только ExpertAnswerVerdict
        answer_verdicts = [
            v for v in expert_verdicts 
            if isinstance(v, ExpertAnswerVerdict)
        ]
        
        for gap in gaps:
            # Ищем соответствующий вердикт эксперта
            for verdict in answer_verdicts:
                if hasattr(verdict, "correct_answer") and verdict.correct_answer:
                    if gap.topic in str(verdict):
                        gap.correct_answer = verdict.correct_answer
                        if hasattr(verdict, "doc_references") and verdict.doc_references:
                            gap.doc_reference = verdict.doc_references[0] if verdict.doc_references else ""
                        break
            
            enriched.append(gap)
        
        return enriched

