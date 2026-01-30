"""ExpertAgent - техническая проверка + валидация вопросов + детекция галлюцинаций"""

from typing import Optional, List
from .base import BaseAgent
from ..schemas.state import InterviewState, AgentResponse
from ..schemas.agents import ExpertAnswerVerdict, ExpertQuestionValidation
from ..services.mcp_client import MCPClient


class ExpertAgent(BaseAgent):
    """Техническая проверка через MCP + DevDocs"""
    
    name = "expert"
    output_schema = ExpertAnswerVerdict
    
    def __init__(self, llm, mcp_client: Optional[MCPClient] = None):
        super().__init__(llm, "src/prompts/expert.txt")
        if mcp_client is not None:
            self.mcp_client = mcp_client
        else:
            try:
                self.mcp_client = MCPClient()
            except Exception as e:
                import warnings
                warnings.warn(f"MCP Client initialization failed: {e}. DevDocs features disabled.")
                self.mcp_client = None
    
    async def process(self, state: InterviewState, context: dict) -> AgentResponse:
        expert_mode = context.get("expert_mode", "check_answer")
        user_input = context.get("user_input", state.last_user_input)
        
        if expert_mode == "validate_question":
            return await self._validate_question(state, context, user_input)
        return await self._check_answer(state, context, user_input)
    
    async def _check_answer(self, state: InterviewState, context: dict, user_input: str) -> AgentResponse:
        """Проверка ответа кандидата"""
        slug = self._get_doc_slug_for_topic(state.current_topic)
        doc_references = []
        correct_answer = None
        is_hallucination = False
        hallucination_details = None
        
        if slug and self.mcp_client:
            try:
                search_results = self.mcp_client.search_docs(slug, state.current_topic, include_content=True)
            except Exception as e:
                import warnings
                warnings.warn(f"DevDocs search failed: {e}")
                search_results = []
        else:
            search_results = []
        
        if search_results:
            doc_references = [f"http://127.0.0.1:9292/docs/{slug}/{r['path']}" for r in search_results[:3]]
            
            # Проверка на галлюцинации
            key_claims = self._extract_claims(user_input)
            if self.mcp_client:
                for claim in key_claims:
                    try:
                        claim_results = self.mcp_client.search_docs(slug, claim, include_content=False)
                        if not claim_results:
                            is_hallucination = True
                            hallucination_details = f"Утверждение '{claim}' не подтверждается документацией"
                            break
                    except Exception:
                        pass
            
            if search_results[0].get("content"):
                correct_answer = search_results[0]["content"][:500]
        
        prompt_context = {
            **context,
            "user_input": user_input,
            "expert_mode": "check_answer",
            "doc_references": "\n".join(doc_references),
            "correct_answer_hint": correct_answer or "",
        }
        
        prompt = self._build_prompt(state, prompt_context)
        verdict = self._invoke_structured(prompt)
        
        verdict.doc_references = doc_references
        if correct_answer and not verdict.correct_answer:
            verdict.correct_answer = correct_answer
        verdict.is_hallucination = is_hallucination
        if hallucination_details:
            verdict.hallucination_details = hallucination_details
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Accuracy: {verdict.factual_accuracy:.2f}, Level: {verdict.complexity_demonstrated}",
            structured_output=verdict,
        )
    
    async def _validate_question(self, state: InterviewState, context: dict, question: str) -> AgentResponse:
        """Валидация вопроса через DevDocs"""
        slug = self._get_doc_slug_for_topic(context.get("question_topic", state.current_topic))
        is_answerable = False
        doc_references = []
        suggested_correction = None
        
        if slug and self.mcp_client:
            try:
                search_results = self.mcp_client.search_docs(slug, question, include_content=False)
                if search_results:
                    is_answerable = True
                    doc_references = [f"http://127.0.0.1:9292/docs/{slug}/{r['path']}" for r in search_results[:3]]
                else:
                    suggested_correction = f"Вопрос не найден в документации {slug}. Попробуйте переформулировать."
            except Exception as e:
                import warnings
                warnings.warn(f"DevDocs validation failed: {e}. Assuming question is valid.")
                is_answerable = True
        elif not self.mcp_client:
            is_answerable = True
        
        validation = ExpertQuestionValidation(
            is_answerable=is_answerable,
            doc_references=doc_references,
            suggested_correction=suggested_correction,
        )
        
        return AgentResponse(
            agent_name=self.name,
            verdict=f"Answerable: {is_answerable}",
            structured_output=validation,
        )
    
    def _get_doc_slug_for_topic(self, topic: str) -> Optional[str]:
        """Получить slug документации для темы (None для концептуальных тем)"""
        if not self.mcp_client:
            return None
        
        topic_lower = topic.lower()
        
        # Концептуальные темы - DevDocs не нужен
        conceptual_keywords = [
            "machine learning", "data science", "ml", "ai", 
            "classification", "regression", "clustering",
            "precision", "recall", "f1", "auc", "roc",
            "feature selection", "cross-validation", "validation",
            "bias", "variance", "overfitting", "underfitting",
            "neural network", "deep learning", "nlp",
            "oop", "solid", "design pattern", "architecture",
            "rest", "api", "microservice", "devops", "ci/cd",
            "algorithm", "data structure", "complexity",
            "statistics", "probability", "math"
        ]
        
        for keyword in conceptual_keywords:
            if keyword in topic_lower:
                return None
        
        try:
            if "python" in topic_lower:
                return self.mcp_client.find_doc_slug("python")
            elif "javascript" in topic_lower or "js" in topic_lower:
                return self.mcp_client.find_doc_slug("javascript")
            elif "java" in topic_lower:
                return self.mcp_client.find_doc_slug("java")
            elif "go" in topic_lower or "golang" in topic_lower:
                return self.mcp_client.find_doc_slug("go")
            elif "rust" in topic_lower:
                return self.mcp_client.find_doc_slug("rust")
            return None
        except Exception:
            return None
    
    def _extract_claims(self, text: str) -> List[str]:
        """Извлечение ключевых утверждений для проверки галлюцинаций"""
        claims = []
        sentences = text.split(".")
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 10 and any(
                keyword in sentence.lower()
                for keyword in ["это", "делает", "работает", "является", "использует"]
            ):
                claims.append(sentence)
        return claims[:5]
