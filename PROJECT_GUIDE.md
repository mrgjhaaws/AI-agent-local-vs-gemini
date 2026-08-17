# AI Agent Project — Full Guide

Every file in this project, what it does, and how to use it.

## Quick start

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
# edit .env: set LLM_PROVIDER and either GEMINI_API_KEY or LOCAL_MODEL
python main.py                    # CLI mode
uvicorn src.api.routes:app --reload   # API mode, docs at /docs
```

---

## Root files

### `main.py`
CLI entry point. Creates an `Agent`, then loops: read input → `agent.run_stream()` → print tokens as they arrive. Type `exit` to quit.

### `requirements.txt`
Pinned dependencies: `python-dotenv`, `requests`, `pydantic`, `fastapi`, `uvicorn`, `pytest`, `httpx`, plus provider SDKs. Install with `pip install -r requirements.txt`.

### `.env`
Your secrets and config — never committed (see `.gitignore`).
```env
LLM_PROVIDER=gemini          # or "local"
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.5-flash
LOCAL_MODEL=llama3.2
LOCAL_LLM_URL=http://localhost:11434
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### `.gitignore`
Excludes `venv/`, `.env`, `__pycache__/`, `*.pyc`, `logs/*.log`, `.vscode/`, `.idea/`, `.DS_Store` from version control.

### `docker-compose.yml`
Optional — spins up Redis (or other supporting services like a vector DB) for future use. Run `docker compose up` if needed; the current agent doesn't require it.

### `README.md`
Short project overview and setup instructions — the first thing anyone sees on GitHub.

---

## `src/agent/` — the decision-making core

### `agent.py`
The heart of the project. The `Agent` class:
1. Registers tools (`calculator`, `weather`, `search`) with the `Executor`
2. `_decide_tool()` — asks the LLM to classify the message as needing a tool or not, via a strict JSON-output prompt
3. `_keyword_fallback()` — regex-based backup routing for when the LLM (especially smaller local models) doesn't return valid JSON
4. `run()` / `run_stream()` — orchestrate: decide → call tool if needed → synthesize a natural-language reply → return (or stream) it

**Use it directly:**
```python
from src.agent.agent import Agent
agent = Agent()
print(agent.run("what's the weather in Ranchi"))
```

### `executor.py`
A simple tool registry. `register_tool(name, func)` adds a tool; `run_tool(name, **kwargs)` calls it by name. Keeps the agent decoupled from tool implementation details.

### `memory.py`
Short-term conversation buffer (last 20 turns by default, via `collections.deque`). Swap this for a vector store (e.g. Chroma, Pinecone) if you need long-term recall across sessions.

### `state.py`
Tracks `conversation_history` and `step_count` for the current run. Lighter-weight than `memory.py` — mainly for logging/debugging step progression.

---

## `src/tools/` — what the agent can do

### `calculator.py`
Evaluates arithmetic expressions safely (restricted character set, no `eval` of arbitrary code). Example: `calculator("23 * 47")` → `"1081"`.

### `weather.py`
Real weather lookup via **Open-Meteo** (free, no API key). Two-step: geocode the city name → fetch current conditions (temperature, humidity, wind, condition text from WMO weather codes).

### `search.py`
Real factual lookup via **DuckDuckGo's Instant Answer API** (free, no API key). Good for definitions and known entities — not a full web search engine.

---

## `src/models/` — LLM provider abstraction

### `llm_client.py`
The `LLMClient` class supports two providers, switched by the `LLM_PROVIDER` env var:
- **`gemini`** — calls Google's Gemini REST API directly (`generateContent` / `streamGenerateContent`)
- **`local`** — calls Ollama's local API (`/api/generate`), no internet or API key required

Exposes `complete(prompt)` (blocking, full response) and `stream_complete(prompt)` (generator, yields chunks as they arrive). The rest of the codebase never touches provider-specific code — only this file does.

### `embeddings.py`
Stub `EmbeddingClient` for future RAG/semantic search work. Not currently wired into the agent.

---

## `src/prompts/` — what the agent is told

### `system_prompts.py`
`SYSTEM_PROMPT` — the base instruction defining the agent's role and tone. Prepended to every LLM call.

### `agent_prompts.py`
Contains `build_tool_selection_prompt()`, a template helper (currently the main routing logic lives inline in `agent.py`'s `TOOL_ROUTING_PROMPT` — this file is where you'd expand to more prompt variants as the project grows).

---

## `src/utils/` — shared plumbing

### `logger.py`
`get_logger(name)` returns a configured logger that writes to both `logs/app.log` and the console, with timestamps and log levels. Used throughout the codebase (`logger.info(...)`).

### `config.py`
Loads `.env` via `python-dotenv` into a typed `Config` class. (Note: `llm_client.py` also calls `load_dotenv()` directly so it works even if `config.py` was never imported — see the troubleshooting note below.)

### `helpers.py`
Small utilities: `truncate(text, max_len)` and `safe_get(dict, key, default)`. No dependencies on the rest of the app.

---

## `src/api/` — HTTP layer

### `routes.py`
FastAPI app with three endpoints:
- `GET /health` — liveness check, returns `{"status": "ok"}`
- `POST /chat` — full request/response, body `{"message": "..."}`, returns `{"reply": "..."}`
- `POST /chat/stream` — same input, streams the reply as plain text chunks (`StreamingResponse`)

Run with `uvicorn src.api.routes:app --reload`. Interactive docs (Swagger UI) at `http://127.0.0.1:8000/docs`.

### `schemas.py`
Pydantic models: `AgentRequest` (the `message` field) and `AgentResponse` (the `reply` field). These define the JSON shape you see in Swagger.

---

## `tests/` — automated checks

Run all of them: `pytest tests/ -v` (needs `pytest` and `httpx` — both in `requirements.txt`).

### `test_agent.py`
Confirms `agent.run()` returns a non-empty string and that `step_count` increments correctly. **Calls your real configured LLM provider.**

### `test_tools.py`
Confirms the calculator returns correct results and rejects disallowed input. Pure logic — no network calls, runs instantly.

### `test_api.py`
Uses FastAPI's `TestClient` to hit `/health` and `/chat` without starting a real server. `/chat` test calls your real LLM provider.

**Useful commands:**
```bash
pytest tests/ -v                    # everything, verbose
pytest tests/test_tools.py          # fast, no LLM calls
pytest -k calculator                # just tests with "calculator" in the name
```

---

## `data/` — sample content

### `examples.json`
Sample input/expected-tool pairs, useful for manual spot-checks or building out a proper eval script later.

### `knowledge_base/`
Empty placeholder — where you'd drop source documents if you add RAG (retrieval-augmented generation) later.

---

## `logs/`
`app.log` is created here at runtime by `logger.py`. Not committed to git (see `.gitignore`) — safe to delete anytime; it'll regenerate.

---

## How a request actually flows

1. **Input** arrives via `main.py` (CLI) or `src/api/routes.py` (`/chat`, `/chat/stream`)
2. **`Agent.run()`** in `agent.py` calls `_decide_tool()`, which prompts the LLM (`llm_client.py`) with the routing prompt
3. If the LLM's JSON is unparseable, `_keyword_fallback()` catches it with regex matching
4. If a tool is needed, `Executor.run_tool()` calls the matching function in `src/tools/`
5. The tool's result is fed back into another LLM call to write a natural final reply
6. If no tool is needed, the LLM answers directly
7. **Output** returns (or streams) back through whichever entry point started the request

---

## Troubleshooting notes learned while building this

- **`.env` not loading**: if you see stub messages like "GEMINI_API_KEY not set" despite having set it, make sure `llm_client.py` has `from dotenv import load_dotenv` + `load_dotenv()` at the top — it doesn't rely on `config.py` being imported first.
- **After editing any file**: fully restart `python main.py` or `uvicorn` — neither picks up `.env` changes without a restart (uvicorn's `--reload` watches code changes, not `.env`).
- **Local models (Ollama) are less reliable at strict JSON output** than Gemini — this is why `_keyword_fallback()` exists in `agent.py`. If a new tool doesn't route correctly with a local model, extend the keyword fallback rather than relying solely on the LLM's JSON.
- **Ollama "timed out waiting for server to start"**: run `ollama serve` manually in a separate terminal before `ollama pull` or using `LLM_PROVIDER=local`.
