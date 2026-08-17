"""Basic calculator tool."""


def calculator(expression: str) -> str:
    """Safely evaluate a simple arithmetic expression, e.g. '2 + 2 * 3'."""
    allowed_chars = set("0123456789+-*/(). ")
    if not set(expression) <= allowed_chars:
        return "Error: expression contains disallowed characters."
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:
        return f"Error: {e}"
