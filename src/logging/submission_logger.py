"""Submission Logger - лог в формате ТЗ для сдачи"""

import json
from pathlib import Path

from ..schemas.logging import SubmissionLog, SubmissionTurn


class SubmissionLogger:
    """Лог в формате ТЗ (interview_log.json)"""
    
    def __init__(self, participant_name: str, logs_dir: str = "logs/submissions"):
        self.participant_name = participant_name
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.log = SubmissionLog(participant_name=participant_name, turns=[], final_feedback="")
    
    def log_turn(self, turn_id: int, agent_message: str, user_message: str, thoughts: dict[str, str]) -> None:
        internal_thoughts = " ".join(f"[{agent.capitalize()}]: {verdict}" for agent, verdict in thoughts.items())
        self.log.turns.append(SubmissionTurn(
            turn_id=turn_id,
            agent_visible_message=agent_message,
            user_message=user_message,
            internal_thoughts=internal_thoughts
        ))
    
    def set_final_feedback(self, feedback: str) -> None:
        self.log.final_feedback = feedback
    
    def _get_next_filename(self, base_name: str = "interview_log") -> str:
        """Автонумерация файлов: interview_log.json → interview_log_1.json → ..."""
        existing_files = list(self.logs_dir.glob(f"{base_name}_*.json"))
        
        if not existing_files:
            if (self.logs_dir / f"{base_name}.json").exists():
                return f"{base_name}_1.json"
            return f"{base_name}.json"
        
        max_num = 0
        for f in existing_files:
            try:
                num_str = f.stem.replace(f"{base_name}_", "")
                max_num = max(max_num, int(num_str))
            except ValueError:
                continue
        
        return f"{base_name}_{max_num + 1}.json"
    
    def save(self, filename: str = None) -> str:
        if filename is None:
            filename = self._get_next_filename()
        
        file_path = self.logs_dir / filename
        data = {
            "participant_name": self.log.participant_name,
            "turns": [
                {
                    "turn_id": turn.turn_id,
                    "agent_visible_message": turn.agent_visible_message,
                    "user_message": turn.user_message,
                    "internal_thoughts": turn.internal_thoughts,
                }
                for turn in self.log.turns
            ],
            "final_feedback": self.log.final_feedback
        }
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return str(file_path)
