"""Agent state management — tracks conversation and task context."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentState:
    conversation_history: list[dict[str, str]] = field(default_factory=list)
    scratchpad: dict[str, Any] = field(default_factory=dict)
    step_count: int = 0

    def add_message(self, role: str, content: str) -> None:
        self.conversation_history.append({"role": role, "content": content})

    def reset(self) -> None:
        self.conversation_history.clear()
        self.scratchpad.clear()
        self.step_count = 0
