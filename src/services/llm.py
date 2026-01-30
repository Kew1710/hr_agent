"""LLM Service с LangGraph + GigaChat structured output"""

from typing import Any, Type
from langchain_gigachat import GigaChat
from langchain_core.runnables import Runnable


class LLMService:
    """Обёртка над GigaChat с поддержкой structured output"""
    
    def __init__(
        self,
        credentials: str,
        model: str = "GigaChat-2-Max",
        scope: str = "GIGACHAT_API_CORP",
        base_url: str = "https://gigachat.devices.sberbank.ru/api/v1",
        auth_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        verify_ssl_certs: bool = False,
    ):
        self.llm = GigaChat(
            credentials=credentials,
            model=model,
            scope=scope,
            base_url=base_url,
            auth_url=auth_url,
            verify_ssl_certs=verify_ssl_certs,
        )
        self.model = model
    
    def with_structured_output(self, schema: Type[Any]) -> Runnable:
        """Возвращает LLM с привязанной Pydantic схемой"""
        return self.llm.with_structured_output(schema)
    
    def invoke_structured(self, prompt: str, schema: Type[Any]) -> Any:
        """Вызов LLM с гарантированным structured output"""
        structured_llm = self.with_structured_output(schema)
        return structured_llm.invoke(prompt)
    
    def invoke_raw(self, prompt: str) -> str:
        """Простой текстовый вызов без structured output"""
        return self.llm.invoke(prompt).content
