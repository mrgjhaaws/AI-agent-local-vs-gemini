"""Search tool — uses DuckDuckGo's free Instant Answer API (no API key required).

Note: this covers factual/reference queries well (definitions, known entities)
but isn't a full web search. For broader web search, swap in Tavily/SerpAPI/Bing
here and keep the same function signature.
"""
import requests


def search(query: str) -> str:
    try:
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()

        abstract = data.get("AbstractText")
        if abstract:
            source = data.get("AbstractSource", "source unknown")
            return f"{abstract} (via {source})"

        related = data.get("RelatedTopics", [])
        for item in related:
            if isinstance(item, dict) and item.get("Text"):
                return item["Text"]

        return f"No direct answer found for '{query}'. Try rephrasing or a more specific query."

    except requests.exceptions.RequestException as e:
        return f"(error) Search failed: {e}"
