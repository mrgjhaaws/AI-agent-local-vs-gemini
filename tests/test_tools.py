"""Tests for individual tools."""
from src.tools.calculator import calculator


def test_calculator_basic_addition():
    assert calculator("2 + 2") == "4"


def test_calculator_rejects_bad_input():
    result = calculator("import os")
    assert result.startswith("Error")
