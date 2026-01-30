"""Конфигурация системы"""

from pydantic.dataclasses import dataclass
from typing import Optional


@dataclass
class Settings:
    """Настройки приложения"""
    # GigaChat
    gigachat_credentials: str
    gigachat_model: str = "GigaChat-2-Max"
    gigachat_scope: str = "GIGACHAT_API_CORP"
    gigachat_base_url: str = "https://gigachat.devices.sberbank.ru/api/v1"
    gigachat_auth_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    
    # DevDocs
    devdocs_base_url: str = "http://127.0.0.1:9292"
    
    # Paths
    data_dir: str = "data"
    logs_dir: str = "logs"
    sessions_dir: str = "data/sessions"
    debug_logs_dir: str = "logs/debug"
    submission_logs_dir: str = "logs/submissions"
    
    @classmethod
    def from_env(cls) -> "Settings":
        """Загрузка настроек из переменных окружения"""
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        
        return cls(
            gigachat_credentials=os.getenv("GIGACHAT_CREDENTIALS", ""),
            gigachat_model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
            gigachat_scope=os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_CORP"),
            gigachat_base_url=os.getenv(
                "GIGACHAT_BASE_URL",
                "https://gigachat.devices.sberbank.ru/api/v1"
            ),
            gigachat_auth_url=os.getenv(
                "GIGACHAT_AUTH_URL",
                "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
            ),
            devdocs_base_url=os.getenv("DEVDOCS_BASE_URL", "http://127.0.0.1:9292"),
        )

