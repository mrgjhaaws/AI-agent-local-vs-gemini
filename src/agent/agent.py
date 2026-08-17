"""Core agent loop: takes user input, decides on tool use, returns a response."""
import json
import re

from src.agent.executor import Executor
from src.agent.memory import Memory
from src.agent.state import AgentState
from src.models.llm_client import LLMClient
from src.prompts.system_prompts import SYSTEM_PROMPT
from src.tools.calculator import calculator
from src.tools.search import search
from src.tools.weather import weather
from src.utils.logger import get_logger

logger = get_logger(__name__)

TOOL_ROUTING_PROMPT = """You are a router that decides whether a tool is needed to answer a user's message.

Available tools:
- calculator(expression: str) — for arithmetic, e.g. "12 * 4 + 1"
- weather(city: str) — for CURRENT weather conditions in a named city (real-time data only)
- search(query: str) — ONLY for facts that change over time or that you cannot answer confidently
  yourself: current events, recent news, live prices/scores, or obscure/ambiguous names you're
  unsure about. If the search query could refer to multiple unrelated things (e.g. a word that is
  both a place and a well-known technology/concept), make the query specific enough to disambiguate
  — e.g. "Java programming language" rather than "java".

Reply with ONLY a JSON object, no other text, in this exact shape:
{{"tool": "calculator" | "weather" | "search" | "none", "arg": "<the argument to pass, or empty string if tool is none>"}}

Prefer "none" for general knowledge, definitions, explanations, how-to questions, or anything you
already know confidently — answer those directly instead of using search. Use "none" also if the
message is conversational or opinion-based.

User message: {user_input}"""


class Agent:
    def __init__(self):
        self.state = AgentState()
        self.memory = Memory()
        self.executor = Executor()
        self.llm = LLMClient()
        self._register_tools()

    def _register_tools(self) -> None:
        self.executor.register_tool("calculator", calculator)
        self.executor.register_tool("search", search)
        self.executor.register_tool("weather", weather)

    def _decide_tool(self, user_input: str) -> dict:
        """Ask the LLM whether a tool is needed, and with what argument.
        Falls back to keyword matching if the model doesn't return valid JSON —
        smaller local models are less reliable at strict structured output than Gemini.
        """
        routing_prompt = TOOL_ROUTING_PROMPT.format(user_input=user_input)
        raw = self.llm.complete(routing_prompt)

        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                decision = json.loads(match.group(0))
                if decision.get("tool") in ("calculator", "weather", "search") and decision.get("arg"):
                    return decision
                if decision.get("tool") == "none":
                    return decision
            except json.JSONDecodeError:
                pass

        logger.info("Router did not return valid JSON, falling back to keyword matching")
        return self._keyword_fallback(user_input)

    @staticmethod
    def _keyword_fallback(user_input: str) -> dict:
        """Simple keyword/regex backup routing for when the LLM router fails to
        produce valid JSON (common with smaller local models)."""
        lowered = user_input.lower()

        weather_match = re.search(
            r"weather.*?(?:in|for|at)\s+([a-zA-Z\s]+)", lowered
        )
        if weather_match:
            city = weather_match.group(1).strip().rstrip("?.!")
            return {"tool": "weather", "arg": city}
        if "weather" in lowered:
            return {"tool": "none", "arg": ""}  # weather mentioned but no city found

        math_match = re.search(r"^[\d\s+\-*/().]+$", user_input.strip())
        if math_match and any(op in user_input for op in "+-*/"):
            return {"tool": "calculator", "arg": user_input.strip()}

        return {"tool": "none", "arg": ""}

    def run(self, user_input: str) -> str:
        self.memory.add("user", user_input)
        self.state.step_count += 1

        decision = self._decide_tool(user_input)
        tool_name = decision.get("tool", "none")

        if tool_name != "none" and decision.get("arg"):
            logger.info("Routing to tool: %s(%r)", tool_name, decision["arg"])
            tool_result = self.executor.run_tool(tool_name, **self._tool_kwargs(tool_name, decision["arg"]))

            synthesis_prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                f"The user asked: {user_input}\n"
                f"A tool returned this result: {tool_result}\n\n"
                f"Write a short, natural reply to the user using this result."
            )
            response = self.llm.complete(synthesis_prompt)
        else:
            prompt = f"{SYSTEM_PROMPT}\n\nUser: {user_input}"
            response = self.llm.complete(prompt)

        self.memory.add("assistant", response)
        logger.info("Step %s complete", self.state.step_count)
        return response

    def run_stream(self, user_input: str):
        """Same routing logic as run(), but yields the final answer incrementally."""
        self.memory.add("user", user_input)
        self.state.step_count += 1

        decision = self._decide_tool(user_input)
        tool_name = decision.get("tool", "none")

        if tool_name != "none" and decision.get("arg"):
            logger.info("Routing to tool: %s(%r)", tool_name, decision["arg"])
            tool_result = self.executor.run_tool(tool_name, **self._tool_kwargs(tool_name, decision["arg"]))
            final_prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                f"The user asked: {user_input}\n"
                f"A tool returned this result: {tool_result}\n\n"
                f"Write a short, natural reply to the user using this result."
            )
        else:
            final_prompt = f"{SYSTEM_PROMPT}\n\nUser: {user_input}"

        full_response = ""
        for chunk in self.llm.stream_complete(final_prompt):
            full_response += chunk
            yield chunk

        self.memory.add("assistant", full_response)
        logger.info("Step %s complete", self.state.step_count)

    @staticmethod
    def _tool_kwargs(tool_name: str, arg: str) -> dict:
        """Map the routed argument to the correct keyword for each tool's signature."""
        arg_names = {"calculator": "expression", "weather": "city", "search": "query"}
        return {arg_names[tool_name]: arg}

