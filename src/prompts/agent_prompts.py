"""Task-specific prompt templates, built from the base system prompt."""
from src.prompts.system_prompts import SYSTEM_PROMPT


def build_tool_selection_prompt(user_input: str, available_tools: list[str]) -> str:
    tools_list = ", ".join(available_tools)
    return f"""{SYSTEM_PROMPT}

Available tools: {tools_list}

User request: {user_input}

Decide whether to use a tool or respond directly."""
