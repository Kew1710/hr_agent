# Multi-Agent Interview Coach

Мультиагентная система для проведения технических интервью на базе GigaChat и LangGraph.

## Архитектура

6 специализированных агентов:
- **Moderator** - валидация ввода, детекция stop-команд и вопросов кандидата
- **Expert** - техническая проверка, детекция галлюцинаций
- **Analyst** - оценка Soft Skills (clarity, honesty, engagement)
- **Strategist** - управление ходом интервью, генерация вопросов
- **Interviewer** - формирование ответа кандидату
- **HiringManager** - финальный вердикт и отчёт

## Установка

```bash
pip install -r requirements.txt
```

## Настройка

Создайте файл `.env`:
```
GIGACHAT_CREDENTIALS=ваш_base64_ключ
```

## Запуск

```bash
python -m src.cli.app start
```

## Структура проекта

```
hr_agents/
├── src/
│   ├── agents/       # Агенты (moderator, expert, analyst, strategist, interviewer, hiring_manager)
│   ├── core/         # Orchestrator, Memory
│   ├── prompts/      # Промпты агентов
│   ├── schemas/      # Pydantic модели
│   ├── services/     # LLM, MCP клиент
│   ├── logging/      # Debug и Submission логгеры
│   └── cli/          # CLI интерфейс
├── mcp_server/       # Клиент DevDocs (опционально)
├── logs/
│   ├── debug/        # Детальные логи
│   └── submissions/  # Логи для сдачи (interview_log.json)
└── data/
    └── topics/       # Конфигурация тем
```

## Формат лога (interview_log.json)

```json
{
  "participant_name": "Григорьев Алексей Владимирович",
  "turns": [
    {
      "turn_id": 1,
      "agent_visible_message": "Привет! Расскажи про свой опыт.",
      "user_message": "Я джун, пишу код 3 месяца.",
      "internal_thoughts": "[Moderator]: Valid [Strategist]: L2 question..."
    }
  ],
  "final_feedback": "..."
}
```

## Требования

- Python 3.10+
- GigaChat API credentials
- DevDocs сервер на localhost:9292 (опционально, для проверки синтаксиса ЯП)
