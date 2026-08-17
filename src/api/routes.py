"""FastAPI routes exposing the agent over HTTP.
Run with: uvicorn src.api.routes:app --reload
"""
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from src.agent.agent import Agent
from src.api.schemas import AgentRequest, AgentResponse

app = FastAPI(title="AI Agent API")
agent = Agent()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=AgentResponse)
def chat(request: AgentRequest):
    reply = agent.run(request.message)
    return AgentResponse(reply=reply)


@app.post("/chat/stream")
def chat_stream(request: AgentRequest):
    """Streams the reply as plain text chunks. Note: Swagger's 'Try it out' waits
    for the full stream before showing anything — use curl -N or a browser fetch
    to see it arrive incrementally."""
    return StreamingResponse(agent.run_stream(request.message), media_type="text/plain")
