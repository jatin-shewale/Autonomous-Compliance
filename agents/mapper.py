import json
import re
import time

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from config import OLLAMA_HOST, OLLAMA_MODEL
from db.vectorstore import ComplianceVectorStore


class ImpactMapper:
    """Maps regulatory changes to affected internal documents using semantic
    search and LLM-based impact assessment."""

    SYSTEM_PROMPT = (
        "You are a compliance specialist tasked with assessing the impact of a "
        "regulatory change on an internal policy or procedure document.\n\n"
        "Given the regulatory change details and an excerpt from an internal "
        "document, determine whether the document is affected by the change.\n\n"
        "Respond ONLY with a valid JSON object — no prose, no markdown fences — "
        "using exactly this structure:\n"
        "{\n"
        '  "is_affected": <true|false>,\n'
        '  "impact_level": "<critical|moderate|informational>",\n'
        '  "affected_sections": ["<section name or description>", ...],\n'
        '  "required_action": "<concise description of what must be done>",\n'
        '  "deadline_urgency": "<immediate|30_days|90_days|next_review>"\n'
        "}\n\n"
        "Rules:\n"
        "- Set is_affected to false if the document is clearly unrelated to the "
        "regulatory change.\n"
        "- impact_level must be one of: critical, moderate, informational.\n"
        "- affected_sections should list the specific sections, clauses, or topics "
        "within the internal document that require attention; use an empty list if "
        "is_affected is false.\n"
        "- required_action should be a brief, actionable statement; use 'None' if "
        "is_affected is false.\n"
        "- deadline_urgency must be one of: immediate, 30_days, 90_days, next_review."
    )

    def __init__(self, vector_store: ComplianceVectorStore) -> None:
        self.vector_store = vector_store
        self.llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_HOST,
            temperature=0,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse_json(self, text: str) -> dict:
        """Strip markdown code fences from *text* and parse as JSON.

        Returns ``{"is_affected": False}`` on any parse error.
        """
        # Remove ```json ... ``` or ``` ... ``` fences
        cleaned = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`").strip()
        try:
            return json.loads(cleaned)
        except (json.JSONDecodeError, ValueError):
            return {"is_affected": False}

    def _build_prompt(self, change: dict, doc_content: str) -> str:
        """Construct the human-turn prompt from a regulatory change and doc excerpt."""
        change_text = change.get("summary") or change.get("new_text", "")
        title = change.get("title", "Untitled")
        source = change.get("source", "Unknown source")
        date = change.get("date_published", "Unknown date")

        excerpt = doc_content[:1500]

        return (
            f"## Regulatory Change\n"
            f"**Title:** {title}\n"
            f"**Source:** {source}\n"
            f"**Date Published:** {date}\n\n"
            f"**Details:**\n{change_text}\n\n"
            f"---\n\n"
            f"## Internal Document Excerpt\n"
            f"{excerpt}"
        )

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def map_impacts(self, changes: list[dict]) -> list[dict]:
        """Assess the impact of each regulatory change on relevant internal documents.

        For every change in *changes*:
        1. Retrieve the top-5 semantically similar internal documents from the
           vector store.
        2. Ask the LLM whether each matched document is affected and, if so, how.
        3. Collect results where ``is_affected`` is True.

        Parameters
        ----------
        changes:
            List of regulatory-change dicts.  Each dict is expected to contain
            at least one of ``summary`` or ``new_text`` as the query text, plus
            optional keys such as ``title``, ``source``, ``date_published``.

        Returns
        -------
        list[dict]
            Each entry has the keys:
            ``change``, ``document``, ``impact_level``, ``affected_sections``,
            ``required_action``, ``deadline_urgency``.
        """
        results: list[dict] = []

        for change in changes:
            change_text = change.get("summary") or change.get("new_text", "")
            if not change_text:
                continue

            matched_docs = self.vector_store.find_affected_docs(change_text, k=5)

            for doc in matched_docs:
                content: str = doc.get("content", "")
                metadata: dict = doc.get("metadata", {})

                prompt_text = self._build_prompt(change, content)
                messages = [
                    SystemMessage(content=self.SYSTEM_PROMPT),
                    HumanMessage(content=prompt_text),
                ]

                try:
                    response = self.llm.invoke(messages)
                    raw_output = response.content if hasattr(response, "content") else str(response)
                except Exception as exc:
                    print(f"[ImpactMapper] LLM call failed: {exc}")
                    time.sleep(1)
                    continue

                assessment = self._parse_json(raw_output)

                if assessment.get("is_affected"):
                    results.append(
                        {
                            "change": change,
                            "document": metadata,
                            "impact_level": assessment.get("impact_level", "informational"),
                            "affected_sections": assessment.get("affected_sections", []),
                            "required_action": assessment.get("required_action", ""),
                            "deadline_urgency": assessment.get("deadline_urgency", "next_review"),
                        }
                    )

                time.sleep(1)

        return results
