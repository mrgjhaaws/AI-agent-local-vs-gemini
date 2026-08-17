"""Small shared helper functions used across the codebase."""


def truncate(text: str, max_len: int = 200) -> str:
    return text if len(text) <= max_len else text[:max_len].rstrip() + "..."


def safe_get(d: dict, key: str, default=None):
    return d.get(key, default) if isinstance(d, dict) else default
