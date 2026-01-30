"""Файловое хранилище для сессий и данных"""

import json
import os
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

from pydantic import TypeAdapter


class FileStorage:
    """Хранилище для сохранения/загрузки данных в JSON"""
    
    def __init__(self, base_dir: str = "data"):
        """
        Инициализация хранилища
        
        Args:
            base_dir: Базовая директория для хранения
        """
        self.base_dir = Path(base_dir)
        self.sessions_dir = self.base_dir / "sessions"
        self._ensure_dirs()
    
    def _ensure_dirs(self) -> None:
        """Создание необходимых директорий"""
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
    
    def save_session(self, session_id: str, state: Any) -> None:
        """
        Сохранение состояния сессии
        
        Args:
            session_id: ID сессии
            state: Состояние для сохранения (Pydantic dataclass)
        """
        file_path = self.sessions_dir / f"{session_id}.json"
        
        # Сериализация через Pydantic
        if hasattr(state, "model_dump"):
            data = state.model_dump()
        elif hasattr(state, "__dict__"):
            data = self._dataclass_to_dict(state)
        else:
            data = state
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_session(self, session_id: str) -> Optional[dict]:
        """
        Загрузка состояния сессии
        
        Args:
            session_id: ID сессии
            
        Returns:
            Словарь с данными сессии или None если не найдено
        """
        file_path = self.sessions_dir / f"{session_id}.json"
        
        if not file_path.exists():
            return None
        
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def _dataclass_to_dict(self, obj: Any) -> dict:
        """Рекурсивная конвертация dataclass в dict"""
        if hasattr(obj, "__dict__"):
            result = {}
            for key, value in obj.__dict__.items():
                if hasattr(value, "__dict__"):
                    result[key] = self._dataclass_to_dict(value)
                elif isinstance(value, list):
                    result[key] = [
                        self._dataclass_to_dict(item) if hasattr(item, "__dict__") else item
                        for item in value
                    ]
                else:
                    result[key] = value
            return result
        return obj
    
    def save_json(self, file_path: Path, data: Any) -> None:
        """
        Сохранение произвольных данных в JSON
        
        Args:
            file_path: Путь к файлу
            data: Данные для сохранения
        """
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if hasattr(data, "model_dump"):
            json_data = data.model_dump()
        elif hasattr(data, "__dict__"):
            json_data = self._dataclass_to_dict(data)
        else:
            json_data = data
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    def load_json(self, file_path: Path) -> Optional[dict]:
        """
        Загрузка данных из JSON
        
        Args:
            file_path: Путь к файлу
            
        Returns:
            Словарь с данными или None если файл не найден
        """
        if not file_path.exists():
            return None
        
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

