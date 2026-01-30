"""CLI приложение с Typer + Rich"""

import typer
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from typing import Optional
import uuid
from datetime import datetime

from ..schemas.config import Settings
from ..schemas.state import InterviewState
from ..services.llm import LLMService
from ..services.storage import FileStorage
from ..services.mcp_client import MCPClient
from ..core.memory import HierarchicalMemory
from ..core.orchestrator import Orchestrator
from ..logging.debug_logger import DebugLogger
from ..logging.submission_logger import SubmissionLogger
from ..agents import (
    ModeratorAgent,
    ExpertAgent,
    AnalystAgent,
    StrategistAgent,
    InterviewerAgent,
    HiringManagerAgent,
)

app = typer.Typer(help="Multi-Agent Interview Coach")
console = Console()


def create_orchestrator(settings: Settings) -> Orchestrator:
    """Создание оркестратора со всеми агентами"""
    # LLM Service
    llm = LLMService(
        credentials=settings.gigachat_credentials,
        model=settings.gigachat_model,
        scope=settings.gigachat_scope,
        base_url=settings.gigachat_base_url,
        auth_url=settings.gigachat_auth_url,
    )
    
    # MCP Client
    mcp_client = MCPClient()
    
    # Memory
    memory = HierarchicalMemory()
    
    # Loggers
    debug_logger = DebugLogger(settings.debug_logs_dir)
    submission_logger = SubmissionLogger(
        participant_name="Григорьев Алексей Владимирович",
        logs_dir=settings.submission_logs_dir
    )
    
    # Agents
    agents = {
        "moderator": ModeratorAgent(llm),
        "expert": ExpertAgent(llm, mcp_client),
        "analyst": AnalystAgent(llm),
        "strategist": StrategistAgent(llm),
        "interviewer": InterviewerAgent(llm),
        "hiring_manager": HiringManagerAgent(llm, memory),
    }
    
    # Orchestrator
    orchestrator = Orchestrator(
        agents=agents,
        memory=memory,
        debug_logger=debug_logger,
        submission_logger=submission_logger,
    )
    
    return orchestrator


async def _start_async(
    topic: Optional[str],
    position: str,
):
    """Асинхронная функция для start"""
    settings = Settings.from_env()
    
    if not settings.gigachat_credentials:
        console.print("[red]Ошибка: GIGACHAT_CREDENTIALS не установлены[/red]")
        return
    
    # Создаём сессию
    session_id = str(uuid.uuid4())
    
    # Создаём состояние (topic может быть None - определится из представления)
    state = InterviewState(
        session_id=session_id,
        target_position=position or "",
        current_topic=topic or "",  # Пустая строка, если не задано
    )
    
    # Создаём оркестратор
    orchestrator = create_orchestrator(settings)
    
    # Настраиваем логгеры
    orchestrator.debug_logger.start_session(session_id)
    orchestrator.submission_logger.participant_name = "Григорьев Алексей Владимирович"
    
    # Сохраняем состояние
    storage = FileStorage(settings.sessions_dir)
    storage.save_session(session_id, state)
    
    topic_info = f"Тема: {topic}" if topic else "Тема: определится из представления"
    position_info = f"Позиция: {position}" if position else ""
    
    panel_content = f"[bold green]Интервью начато![/bold green]\nСессия: {session_id}\n{topic_info}"
    if position_info:
        panel_content += f"\n{position_info}"
    
    console.print(Panel.fit(panel_content, title="Interview Coach"))
    
    # Интерактивный цикл
    console.print("\n[bold]Введите ваше представление (например: 'Привет, я Вася, middle python разработчик'):[/bold]")
    
    while True:
        user_input = Prompt.ask("\n[cyan]Вы[/cyan]")
        
        if not user_input.strip():
            continue
        
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Обработка...", total=None)
                response = await orchestrator.process_turn(state, user_input)
                progress.update(task, completed=True)
            
            console.print(f"\n[bold green]Интервьюер:[/bold green] {response}\n")
            
            # Сохраняем состояние
            storage.save_session(session_id, state)
            
            # Проверяем завершение
            if state.interview_complete:
                console.print("[bold yellow]Интервью завершено![/bold yellow]")
                break
        
        except KeyboardInterrupt:
            console.print("\n[yellow]Прервано пользователем[/yellow]")
            break
        except Exception as e:
            console.print(f"[red]Ошибка: {e}[/red]")
            import traceback
            traceback.print_exc()


@app.command()
def start(
    topic: Optional[str] = typer.Option(None, help="Тема интервью (опционально, определяется из представления)"),
    position: Optional[str] = typer.Option(None, help="Позиция (опционально)"),
):
    """Начать новое интервью"""
    import asyncio
    asyncio.run(_start_async(topic, position))


async def _resume_async(session_id: str):
    """Асинхронная функция для resume"""
    settings = Settings.from_env()
    storage = FileStorage(settings.sessions_dir)
    
    session_data = storage.load_session(session_id)
    if not session_data:
        console.print(f"[red]Сессия {session_id} не найдена[/red]")
        return
    
    # Восстанавливаем состояние (упрощённо)
    state = InterviewState(**session_data)
    
    orchestrator = create_orchestrator(settings)
    orchestrator.debug_logger.start_session(session_id)
    
    console.print(f"[green]Сессия {session_id} восстановлена[/green]")
    
    # Интерактивный цикл
    while True:
        user_input = Prompt.ask("\n[cyan]Вы[/cyan]")
        
        if not user_input.strip():
            continue
        
        try:
            response = await orchestrator.process_turn(state, user_input)
            console.print(f"\n[bold green]Интервьюер:[/bold green] {response}\n")
            
            storage.save_session(session_id, state)
            
            if state.interview_complete:
                break
        
        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[red]Ошибка: {e}[/red]")


@app.command()
def resume(
    session_id: str = typer.Argument(..., help="ID сессии для продолжения"),
):
    """Продолжить существующую сессию"""
    import asyncio
    asyncio.run(_resume_async(session_id))


@app.command()
def report(
    session_id: str = typer.Argument(..., help="ID сессии"),
):
    """Показать отчёт по сессии"""
    settings = Settings.from_env()
    storage = FileStorage(settings.sessions_dir)
    
    session_data = storage.load_session(session_id)
    if not session_data:
        console.print(f"[red]Сессия {session_id} не найдена[/red]")
        raise typer.Exit(1)
    
    # Загружаем submission log
    from pathlib import Path
    log_path = Path(settings.submission_logs_dir) / "interview_log.json"
    
    if log_path.exists():
        import json
        with open(log_path, "r", encoding="utf-8") as f:
            log_data = json.load(f)
        
        console.print(Panel.fit(
            json.dumps(log_data, ensure_ascii=False, indent=2),
            title="Interview Log"
        ))
    else:
        console.print("[yellow]Лог не найден[/yellow]")


if __name__ == "__main__":
    app()

