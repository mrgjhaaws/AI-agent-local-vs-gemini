"""Embedding client wrapper for semantic search / RAG."""
import os


class EmbeddingClient:
    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model
        self.api_key = os.getenv("OPENAI_API_KEY")

    def embed(self, text: str) -> list[float]:
        """Return an embedding vector for the given text.
        Replace this stub with a real embeddings API call.
        """
        if not self.api_key:
            return [0.0] * 8  # placeholder vector
        return [0.0] * 1536  # placeholder for real embedding dimension
