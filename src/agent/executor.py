"""Executes tool calls requested by the agent."""
from typing import Any, Callable


class Executor:
    def __init__(self):
        self._tools: dict[str, Callable] = {}

    def register_tool(self, name: str, func: Callable) -> None:
        self._tools[name] = func

    def run_tool(self, name: str, **kwargs: Any) -> Any:
        if name not in self._tools:
            raise ValueError(f"Unknown tool: {name}")
        return self._tools[name](**kwargs)

    def available_tools(self) -> list[str]:
        return list(self._tools.keys())
