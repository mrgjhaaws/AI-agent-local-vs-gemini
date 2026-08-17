"""
LLM client wrapper — supports two providers, switched via the LLM_PROVIDER env var:

  LLM_PROVIDER=gemini   -> uses Google's Gemini API (needs GEMINI_API_KEY)
  LLM_PROVIDER=local    -> uses a local model via Ollama (no API key, runs offline)

The rest of the codebase only talks to LLMClient.complete() — it never needs
to know which provider is behind it.
"""
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()


class LLMClient:
    def __init__(self, provider: str | None = None, model: str | None = None):
        self.provider = provider or os.getenv("LLM_PROVIDER", "gemini")

        if self.provider == "gemini":
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
            self.api_key = os.getenv("GEMINI_API_KEY")
        elif self.provider == "local":
            self.model = model or os.getenv("LOCAL_MODEL", "llama3.2")
            self.base_url = os.getenv("LOCAL_LLM_URL", "http://localhost:11434")
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {self.provider}")

    def complete(self, prompt: str, **kwargs) -> str:
        """Send a prompt to whichever provider is configured and return the text reply."""
        if self.provider == "gemini":
            return self._complete_gemini(prompt)
        return self._complete_local(prompt)

    def stream_complete(self, prompt: str, **kwargs):
        """Yield the response incrementally as it's generated (generator of text chunks)."""
        if self.provider == "gemini":
            yield from self._stream_gemini(prompt)
        else:
            yield from self._stream_local(prompt)

    # ---- Gemini (cloud) ----
    def _complete_gemini(self, prompt: str) -> str:
        if not self.api_key:
            return "(stub) GEMINI_API_KEY not set — add it to .env to enable Gemini."

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}

        try:
            resp = requests.post(url, json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except requests.exceptions.RequestException as e:
            return f"(error) Gemini request failed: {e}"
        except (KeyError, IndexError):
            return "(error) Unexpected Gemini response format."

    # ---- Local (Ollama) ----
    def _complete_local(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": False}

        try:
            resp = requests.post(url, json=payload, timeout=60)
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
        except requests.exceptions.ConnectionError:
            return (
                f"(error) Could not reach local LLM at {self.base_url}. "
                "Is Ollama running? Try: ollama serve"
            )
        except requests.exceptions.RequestException as e:
            return f"(error) Local LLM request failed: {e}"

    # ---- Streaming: Gemini ----
    def _stream_gemini(self, prompt: str):
        if not self.api_key:
            yield "(stub) GEMINI_API_KEY not set — add it to .env to enable Gemini."
            return

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:streamGenerateContent?alt=sse&key={self.api_key}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}

        try:
            with requests.post(url, json=payload, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data: "):
                        continue
                    chunk_json = line[len("data: "):]
                    try:
                        chunk = json.loads(chunk_json)
                        text = chunk["candidates"][0]["content"]["parts"][0]["text"]
                        yield text
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
        except requests.exceptions.RequestException as e:
            yield f"(error) Gemini stream failed: {e}"

    # ---- Streaming: Local (Ollama) ----
    def _stream_local(self, prompt: str):
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": True}

        try:
            with requests.post(url, json=payload, stream=True, timeout=120) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        if chunk.get("response"):
                            yield chunk["response"]
                    except json.JSONDecodeError:
                        continue
        except requests.exceptions.ConnectionError:
            yield (
                f"(error) Could not reach local LLM at {self.base_url}. "
                "Is Ollama running? Try: ollama serve"
            )
        except requests.exceptions.RequestException as e:
            yield f"(error) Local LLM stream failed: {e}"
