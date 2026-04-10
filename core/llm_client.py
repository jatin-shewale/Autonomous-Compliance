import json
import time
from typing import Any

import requests
from requests.exceptions import RequestException

from config.settings import (
    LLM_SYSTEM_PROMPT,
    OLLAMA_HOST,
    OLLAMA_MODEL,
    OLLAMA_MAX_TOKENS,
    OLLAMA_TIMEOUT,
)
from utils.logger import get_logger

logger = get_logger("llm_client")


def _compose_prompt(system: str, user_prompt: str) -> str:
    return f"System: {system}\n\nUser: {user_prompt}"


def _extract_text(payload: dict[str, Any]) -> str:
    if "response" in payload:
        return payload.get("response", "")
    if "choices" in payload:
        return "".join(choice.get("text", "") for choice in payload["choices"])
    if "results" in payload:
        return "".join(result.get("content", "") for result in payload["results"])
    return payload.get("output", "") or payload.get("text", "") or ""


def _parse_ollama_payload(response: requests.Response) -> dict[str, Any]:
    try:
        return response.json()
    except ValueError:
        text = response.text.strip()
        if not text:
            return {}

        merged: dict[str, Any] = {}
        response_parts: list[str] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            chunk = json.loads(line)
            if "response" in chunk:
                response_parts.append(chunk["response"])
            merged.update(chunk)

        if response_parts:
            merged["response"] = "".join(response_parts)
        return merged


def call_llm(
    prompt: str,
    system: str = LLM_SYSTEM_PROMPT,
    temperature: float = 0.0,
    max_tokens: int | None = None,
    retries: int = 3,
) -> str:
    """
    Execute an Ollama completion. Minimal randomness to avoid hallucinations.
    """
    full_prompt = _compose_prompt(system, prompt)
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": full_prompt,
        "temperature": temperature,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens or OLLAMA_MAX_TOKENS,
        },
        "stream": False,
    }

    for attempt in range(1, retries + 1):
        try:
            logger.debug(f"Ollama call attempt {attempt} with model={OLLAMA_MODEL}")
            response = requests.post(
                f"{OLLAMA_HOST}/api/generate",
                json=payload,
                timeout=OLLAMA_TIMEOUT,
            )
            response.raise_for_status()
            data = _parse_ollama_payload(response)
            text = _extract_text(data)
            logger.debug(f"Ollama response length: {len(text)}")
            return text
        except RequestException as exc:
            logger.warning(f"Ollama attempt {attempt} failed: {exc}")
            if attempt < retries:
                time.sleep(2 ** attempt)
            else:
                raise
    return ""
