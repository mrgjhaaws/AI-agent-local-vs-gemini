"""Tests for the core agent loop."""
from src.agent.agent import Agent


def test_agent_run_returns_string():
    agent = Agent()
    response = agent.run("Hello")
    assert isinstance(response, str)
    assert len(response) > 0


def test_agent_tracks_step_count():
    agent = Agent()
    agent.run("first")
    agent.run("second")
    assert agent.state.step_count == 2
