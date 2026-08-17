"""Pydantic request/response schemas for the API layer."""
from pydantic import BaseModel


class AgentRequest(BaseModel):
    message: str


class AgentResponse(BaseModel):
    reply: str
