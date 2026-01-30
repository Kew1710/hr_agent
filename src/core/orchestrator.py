"""Orchestrator - активный диспетчер агентов"""

from typing import Any, Optional, Literal
from datetime import datetime

from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import (
    ModeratorVerdict,
    ExpertAnswerVerdict,
    ExpertQuestionValidation,
    AnalystVerdict,
    StrategistDecision,
    InterviewerResponse,
    HiringDecision,
)
from ..schemas.logging import DebugLogEntry
from ..core.memory import HierarchicalMemory
from ..logging.debug_logger import DebugLogger
from ..logging.submission_logger import SubmissionLogger
from ..agents.base import BaseAgent


class Orchestrator:
    """Активный диспетчер агентов с жёсткой логикой на основе Moderator"""
    
    MAX_QUESTION_RETRIES = 3
    
    def __init__(
        self,
        agents: dict[str, BaseAgent],
        memory: HierarchicalMemory,
        debug_logger: DebugLogger,
        submission_logger: SubmissionLogger,
    ):
        """
        Инициализация оркестратора
        
        Args:
            agents: Словарь агентов {name: agent}
            memory: Иерархическая память
            debug_logger: Debug логгер
            submission_logger: Submission логгер
        """
        self.agents = agents
        self.memory = memory
        self.debug_logger = debug_logger
        self.submission_logger = submission_logger
        
        # Для отслеживания вызовов
        self._call_sequence: list[str] = []
        self._verdicts: dict[str, Any] = {}
        self._all_expert_verdicts: list[ExpertAnswerVerdict] = []
        self._all_analyst_verdicts: list[AnalystVerdict] = []
    
    async def process_turn(self, state: InterviewState, user_input: str) -> str:
        """
        Обработка одного хода интервью
        
        Args:
            state: Текущее состояние
            user_input: Ввод пользователя
            
        Returns:
            Ответ интервьюера
        """
        state.last_user_input = user_input
        state.current_step += 1
        
        # Сбрасываем состояние для нового хода
        self._call_sequence = []
        self._verdicts = {}
        
        if state.phase == "init":
            return await self._process_init(state, user_input)
        else:
            return await self._process_interview(state, user_input)
    
    async def _process_init(self, state: InterviewState, user_input: str) -> str:
        """Обработка первого сообщения (представление)"""
        
        # 1. Strategist парсит представление + генерирует первый вопрос
        strategist_response = await self._dispatch(
            "strategist", state, user_input, mode="init"
        )
        strategist_decision: StrategistDecision = strategist_response.structured_output
        
        # 2. Обновляем state из парсинга
        if strategist_decision.parsed_candidate_name:
            state.candidate_name = strategist_decision.parsed_candidate_name
        if strategist_decision.parsed_claimed_level:
            state.claimed_level = strategist_decision.parsed_claimed_level
            state.complexity_level = self._level_to_complexity(
                strategist_decision.parsed_claimed_level
            )
        if strategist_decision.parsed_stack:
            state.claimed_stack = strategist_decision.parsed_stack
            if not state.current_topic and strategist_decision.parsed_stack:
                state.current_topic = strategist_decision.parsed_stack[0]
        
        # 3. Валидируем вопрос через Expert (если требуется)
        validated_question = await self._validate_question_loop(
            state, strategist_decision.generated_question, strategist_decision.requires_docs
        )
        
        # 4. Сохраняем вопрос в память
        self.memory.add_asked_question(validated_question)
        
        # 5. Interviewer формирует приветствие + вопрос
        memory_context = self._get_interviewer_memory_context(state)
        interviewer_response = await self._dispatch(
            "interviewer", state, user_input,
            extra_context={
                "question": validated_question,
                "mode": "greeting",
                **memory_context
            }
        )
        response_text = interviewer_response.structured_output.message
        
        # 6. Переключаем фазу
        state.phase = "interview"
        
        # 7. Логирование
        self._log_turn(state, user_input, response_text)
        self.memory.add_exchange(user_input, response_text)
        
        return response_text
    
    async def _process_interview(self, state: InterviewState, user_input: str) -> str:
        """Основной цикл интервью"""
        
        # 1. ВСЕГДА начинаем с Moderator
        moderator_response = await self._dispatch("moderator", state, user_input)
        moderator_verdict: ModeratorVerdict = moderator_response.structured_output
        
        # 2. Обработка специальных случаев на основе Moderator
        
        # 2.1. STOP_COMMAND
        if moderator_verdict.issue_type == "stop_command":
            return await self._generate_final_summary(state)
        
        # 2.2. TECHNICAL_ISSUE
        if moderator_verdict.issue_type == "technical_issue":
            memory_context = self._get_interviewer_memory_context(state)
            interviewer_response = await self._dispatch(
                "interviewer", state, user_input,
                extra_context={
                    "mode": "recovery",
                    **memory_context
                }
            )
            response_text = interviewer_response.structured_output.message
            self._log_turn(state, user_input, response_text)
            self.memory.add_exchange(user_input, response_text)
            return response_text
        
        # 2.3. DIALOGUE_QUESTION - вопрос про контекст диалога
        if moderator_verdict.issue_type == "dialogue_question":
            # Strategist смотрит RAG и формирует ответ
            strategist_response = await self._dispatch(
                "strategist", state, user_input,
                extra_context={
                    "mode": "dialogue_answer",
                    "dialogue_question": moderator_verdict.candidate_question_text,
                    "memory_context": self.memory.get_context_for_agents(),
                }
            )
            strategist_decision: StrategistDecision = strategist_response.structured_output
            
            # Interviewer формирует финальный ответ
            memory_context = self._get_interviewer_memory_context(state)
            interviewer_response = await self._dispatch(
                "interviewer", state, user_input,
                extra_context={
                    "mode": "dialogue_answer",
                    "candidate_question": moderator_verdict.candidate_question_text,
                    "dialogue_answer_from_strategist": strategist_decision.dialogue_response,
                    **memory_context
                }
            )
            response_text = interviewer_response.structured_output.message
            self._log_turn(state, user_input, response_text)
            self.memory.add_exchange(user_input, response_text)
            return response_text
        
        # 2.4. CANDIDATE_QUESTION - вопрос про работу
        if moderator_verdict.issue_type == "candidate_question":
            memory_context = self._get_interviewer_memory_context(state)
            interviewer_response = await self._dispatch(
                "interviewer", state, user_input,
                extra_context={
                    "mode": "role_reversal",
                    "candidate_question": moderator_verdict.candidate_question_text,
                    **memory_context
                }
            )
            response_text = interviewer_response.structured_output.message
            self._log_turn(state, user_input, response_text)
            self.memory.add_exchange(user_input, response_text)
            return response_text
        
        # 2.5. ОФФТОП - нужен последний вопрос от Strategist
        if not moderator_verdict.is_valid and moderator_verdict.issue_type == "offtopic":
            # Получаем последний вопрос из памяти
            asked_questions = self.memory.get_asked_questions()
            last_question = asked_questions[-1] if asked_questions else ""
            
            # Interviewer переформулирует вопрос
            memory_context = self._get_interviewer_memory_context(state)
            interviewer_response = await self._dispatch(
                "interviewer", state, user_input,
                extra_context={
                    "mode": "redirect",
                    "message": moderator_verdict.redirect_message or "Давайте вернёмся к техническим вопросам.",
                    "last_question": last_question,
                    **memory_context
                }
            )
            response_text = interviewer_response.structured_output.message
            self._log_turn(state, user_input, response_text)
            self.memory.add_exchange(user_input, response_text)
            return response_text
        
        # 3. ВАЛИДНЫЙ ОТВЕТ - обычный поток
        if moderator_verdict.is_valid:
            # 3.1. Expert проверяет ОТВЕТ кандидата
            expert_response = await self._dispatch(
                "expert", state, user_input,
                expert_mode="check_answer"
            )
            expert_verdict: ExpertAnswerVerdict = expert_response.structured_output
            self._all_expert_verdicts.append(expert_verdict)
            
            # Определяем, признал ли кандидат незнание
            candidate_admitted_ignorance = (
                "не знаю" in user_input.lower() or 
                "затрудняюсь" in user_input.lower() or
                (len(expert_verdict.errors) > 0 and any("не дал ответа" in str(err).lower() for err in expert_verdict.errors))
            )
            
            # 3.2. Analyst оценивает ТОЛЬКО soft skills
            analyst_response = await self._dispatch(
                "analyst", state, user_input,
                extra_context={"expert_verdict": expert_verdict}
            )
            analyst_verdict: AnalystVerdict = analyst_response.structured_output
            self._all_analyst_verdicts.append(analyst_verdict)
            
            # 3.3. Strategist решает + генерирует вопрос
            strategist_response = await self._dispatch(
                "strategist", state, user_input,
                extra_context={
                    "expert_verdict": expert_verdict,
                    "analyst_verdict": analyst_verdict,
                    "memory_context": self.memory.get_context_for_agents(),
                }
            )
            strategist_decision: StrategistDecision = strategist_response.structured_output
            
            # Обновляем состояние на основе решения
            state.complexity_level = strategist_decision.next_complexity
            if strategist_decision.next_topic:
                state.current_topic = strategist_decision.next_topic
            
            # 3.4. Валидируем вопрос через Expert (если требуется)
            validated_question = await self._validate_question_loop(
                state, strategist_decision.generated_question, strategist_decision.requires_docs
            )
            
            # 3.5. Сохраняем вопрос в память
            self.memory.add_asked_question(validated_question)
            
            # 3.6. Сохраняем тему в память (если есть результаты)
            if state.topics_covered and len(state.topics_covered) > 0:
                topic_result = state.topics_covered[-1]
                self.memory.add_covered_topic(state.current_topic, topic_result)
            
            # 3.7. Interviewer формирует финальный ответ
            memory_context = self._get_interviewer_memory_context(state)
            interviewer_response = await self._dispatch(
                "interviewer", state, user_input,
                extra_context={
                    "question": validated_question,
                    "mode": "normal",
                    "expert_verdict": expert_verdict,
                    "analyst_verdict": analyst_verdict,
                    "candidate_admitted_ignorance": candidate_admitted_ignorance,
                    "correct_answer": getattr(expert_verdict, "correct_answer", "") or "",
                    **memory_context
                }
            )
            response_text = interviewer_response.structured_output.message
            
            # 3.8. Логирование
            self._log_turn(state, user_input, response_text)
            self.memory.add_exchange(user_input, response_text)
            
            return response_text
        
        # Fallback - если что-то пошло не так
        return "Извините, произошла ошибка при обработке запроса."
    
    async def _generate_final_summary(self, state: InterviewState) -> str:
        """Генерация финального отчёта через HiringManager"""
        # Агрегируем все данные для HiringManager
        context = {
            "all_expert_verdicts": self._all_expert_verdicts,
            "all_analyst_verdicts": self._all_analyst_verdicts,
            "memory_context": self.memory.get_context_for_agents(),
        }
        
        hiring_response = await self._dispatch(
            "hiring_manager", state, "",
            extra_context=context
        )
        hiring_decision: HiringDecision = hiring_response.structured_output
        
        # Форматируем для вывода
        from ..schemas.feedback import SummaryReport
        summary = SummaryReport(
            grade=hiring_decision.grade,
            hiring_recommendation=hiring_decision.hiring_recommendation,
            confidence_score=hiring_decision.confidence_score,
            confirmed_skills=hiring_decision.confirmed_skills,
            knowledge_gaps=hiring_decision.knowledge_gaps,
            clarity=hiring_decision.clarity_score,
            honesty=hiring_decision.honesty_score,
            engagement=hiring_decision.engagement_score,
            soft_skills_notes=hiring_decision.soft_skills_summary,
            roadmap=hiring_decision.roadmap,
        )
        
        summary_text = summary.format_text()
        
        # Сохраняем в submission log
        self.submission_logger.set_final_feedback(summary_text)
        self.submission_logger.save()
        
        state.interview_complete = True
        state.phase = "closing"
        
        return summary_text
    
    async def _validate_question_loop(
        self,
        state: InterviewState,
        question: str,
        requires_docs: bool = True
    ) -> str:
        """
        Цикл валидации вопроса через Expert
        
        Args:
            state: Текущее состояние
            question: Вопрос для валидации
            requires_docs: Требуется ли проверка в DevDocs (если False, пропускаем валидацию)
        """
        # Если не требуется проверка в DevDocs, возвращаем вопрос как есть
        if not requires_docs:
            return question
        
        for attempt in range(self.MAX_QUESTION_RETRIES):
            validation_response = await self._dispatch(
                "expert", state, question,
                expert_mode="validate_question",
                extra_context={"question_topic": state.current_topic}
            )
            validation = validation_response.structured_output
            
            if validation.is_answerable:
                return question
            
            # Регенерация через Strategist
            strategist_response = await self._dispatch(
                "strategist", state, question,
                extra_context={
                    "mode": "regenerate",
                    "reason": validation.suggested_correction or "Вопрос не найден в документации",
                    "memory_context": self.memory.get_context_for_agents(),
                }
            )
            question = strategist_response.structured_output.generated_question
            # Обновляем requires_docs из нового решения
            requires_docs = strategist_response.structured_output.requires_docs
            # Если новый вопрос не требует docs, возвращаем его
            if not requires_docs:
                return question
        
        return question
    
    async def _dispatch(
        self,
        agent_name: str,
        state: InterviewState,
        user_input: str,
        expert_mode: Optional[str] = None,
        mode: Optional[str] = None,
        extra_context: Optional[dict] = None,
    ) -> AgentResponse:
        """
        Вызов агента с передачей контекста
        
        Args:
            agent_name: Имя агента
            state: Текущее состояние
            user_input: Ввод пользователя
            expert_mode: Режим для Expert (check_answer/validate_question)
            mode: Режим работы
            extra_context: Дополнительный контекст
            
        Returns:
            AgentResponse от агента
        """
        agent = self.agents.get(agent_name)
        if not agent:
            raise ValueError(f"Agent not found: {agent_name}")
        
        # Формируем контекст
        context = {
            "user_input": user_input,
            "previous_verdicts": {k: str(v) for k, v in self._verdicts.items()},
            "memory_context": self.memory.get_context_for_agents(),
        }
        
        if expert_mode:
            context["expert_mode"] = expert_mode
        if mode:
            context["mode"] = mode
        if extra_context:
            context.update(extra_context)
        
        # Вызываем агента
        result = await agent.process(state, context)
        
        # Сохраняем для следующих агентов
        self._call_sequence.append(agent_name)
        self._verdicts[agent_name] = result.structured_output
        
        return result
    
    def _log_turn(self, state: InterviewState, user_input: str, response: str) -> None:
        """Двойное логирование"""
        # Debug log - детальный
        self.debug_logger.log_turn(DebugLogEntry(
            step=state.current_step,
            timestamp=datetime.now().isoformat(),
            user_input=user_input,
            agent_calls=[{"agent": name} for name in self._call_sequence],
            internal_monologue={name: str(v) for name, v in self._verdicts.items()},
            orchestrator_decision=str(self._verdicts.get("strategist", "N/A")),
            assistant_response=response
        ))
        
        # Submission log - формат ТЗ
        self.submission_logger.log_turn(
            turn_id=state.current_step,
            agent_message=response,
            user_message=user_input,
            thoughts={name: str(v) for name, v in self._verdicts.items()}
        )
    
    def _get_interviewer_memory_context(self, state: InterviewState) -> dict:
        """
        Формирование контекста памяти для Interviewer
        
        Returns:
            Словарь с контекстом памяти (last_question, recent_exchanges, candidate_name)
        """
        asked_questions = self.memory.get_asked_questions()
        last_question = asked_questions[-1] if asked_questions else ""
        
        memory_data = self.memory.get_context_for_agents()
        recent_exchanges = memory_data.get("recent_exchanges", [])
        
        # Форматируем recent_exchanges для промпта
        exchanges_text = "\n".join([
            f"Кандидат: {ex.get('user_input', '')}\nИнтервьюер: {ex.get('assistant_response', '')}"
            for ex in recent_exchanges[-3:]  # Последние 3 обмена
        ])
        
        return {
            "last_question": last_question,
            "recent_exchanges": exchanges_text or "Нет предыдущих обменов",
            "candidate_name": state.candidate_name or "Кандидат"
        }
    
    def _level_to_complexity(
        self,
        level: Optional[str]
    ) -> Literal["L1", "L2", "L3", "L4"]:
        """Конвертация уровня кандидата в начальную сложность"""
        mapping = {
            "junior": "L1",
            "middle": "L2",
            "senior": "L3"
        }
        return mapping.get(level, "L2")
