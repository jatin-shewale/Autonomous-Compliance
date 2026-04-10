import json
import re
import time

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from config import OLLAMA_MODEL, OLLAMA_HOST


class DiffAgent:
    SYSTEM_PROMPT = (
        "You are a regulatory compliance expert. Your task is to compare two versions "
        "of regulatory text and identify all meaningful changes between them.\n\n"
        "Return ONLY a JSON array where each element represents a single change and has "
        "exactly these fields:\n"
        "  - section: the section or clause identifier where the change occurs (string)\n"
        "  - old_text: the original text before the change (empty string if added)\n"
        "  - new_text: the updated text after the change (empty string if removed)\n"
        "  - change_type: one of 'added', 'removed', or 'modified'\n"
        "  - significance: one of 'high', 'medium', or 'low'\n"
        "  - summary: a concise one-sentence description of what changed and why it matters\n\n"
        "Do NOT include any explanation, markdown formatting, or text outside the JSON array."
    )

    def __init__(self):
        self.llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_HOST,
            temperature=0,
        )

    def _parse_json(self, text: str) -> list[dict]:
        """Strip markdown code fences and parse JSON. Returns [] on error."""
        # Remove ```json ... ``` or ``` ... ``` fences
        text = text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()

        try:
            result = json.loads(text)
            if isinstance(result, list):
                return result
            return []
        except (json.JSONDecodeError, ValueError):
            return []

    def compute_diff(self, old_text: str, new_text: str) -> list[dict]:
        """
        Compare old_text and new_text and return a list of change dicts.

        - Returns [] if new_text is empty.
        - If old_text is empty, treats new_text as a brand-new regulation (all provisions added).
        - Otherwise performs a full comparison of both texts.
        - Each text is truncated to 3000 characters before being sent to the LLM.
        """
        if not new_text or not new_text.strip():
            return []

        try:
            old_text_truncated = (old_text or "")[:3000]
            new_text_truncated = new_text[:3000]

            if not old_text or not old_text.strip():
                # Treat the entire new_text as a newly added regulation
                human_content = (
                    "The following is a brand-new regulation with no prior version. "
                    "Identify all provisions as 'added' changes.\n\n"
                    "NEW REGULATION:\n"
                    f"{new_text_truncated}"
                )
            else:
                human_content = (
                    "Compare the following two versions of a regulation and list all changes.\n\n"
                    "OLD VERSION:\n"
                    f"{old_text_truncated}\n\n"
                    "NEW VERSION:\n"
                    f"{new_text_truncated}"
                )

            messages = [
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=human_content),
            ]

            response = self.llm.invoke(messages)
            time.sleep(1)

            raw_text = response.content if hasattr(response, "content") else str(response)
            return self._parse_json(raw_text)

        except Exception as e:
            print(f"[Differ] Error during compute_diff: {e}")
            return []
