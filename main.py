"""
Entry point to run the agent (CLI mode).
For API mode, run: uvicorn src.api.routes:app --reload
"""
import sys

from src.agent.agent import Agent
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    agent = Agent()
    logger.info("Agent started. Type 'exit' to quit.")
    print("AI Agent ready. Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ")
        if user_input.strip().lower() in ("exit", "quit"):
            break

        print("Agent: ", end="", flush=True)
        for chunk in agent.run_stream(user_input):
            print(chunk, end="", flush=True)
            sys.stdout.flush()
        print("\n")


if __name__ == "__main__":
    main()
