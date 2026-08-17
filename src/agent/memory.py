"""Simple in-memory conversation memory. Swap for a vector store as it grows."""
from collections import deque


class Memory:
    def __init__(self, max_turns: int = 20):
        self.max_turns = max_turns
        self._buffer: deque[dict[str, str]] = deque(maxlen=max_turns)

    def add(self, role: str, content: str) -> None:
        self._buffer.append({"role": role, "content": content})

    def get_recent(self) -> list[dict[str, str]]:
        return list(self._buffer)

    def clear(self) -> None:
        self._buffer.clear()
