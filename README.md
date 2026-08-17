# AI Agent Project

A minimal, extensible starter structure for building AI agents beyond the single-file prototype stage.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then fill in your API keys
```

## Usage

```bash
python main.py
```

## Project layout

- `src/agent/` — core agent loop, execution, state, memory
- `src/tools/` — tools the agent can call (search, calculator, weather, ...)
- `src/models/` — LLM/embedding client wrappers and model configuration
- `src/prompts/` — system and agent prompt templates
- `src/utils/` — logging, config loading, helpers
- `src/api/` — FastAPI routes and request/response schemas
- `tests/` — unit and integration tests
- `data/` — sample data, knowledge base, evaluation sets
- `logs/` — runtime logs

## Adding a capability

- New tool → add it to `src/tools/`, register it in `src/agent/agent.py`
- New model/provider → update `src/models/`
- New behavior/persona → edit `src/prompts/`
- Something broke → check `logs/` and `tests/`
