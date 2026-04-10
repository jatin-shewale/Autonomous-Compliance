import time

from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

from config import OLLAMA_HOST, OLLAMA_MODEL


class DraftAgent:
    SYSTEM_PROMPT = (
        "You are a compliance policy drafting assistant. Your task is to generate formal "
        "amendment language for internal policy and compliance documents. "
        "Each amendment you produce MUST include all of the following sections, clearly labeled:\n\n"
        "1. DOCUMENT NAME AND SECTION REFERENCE: Identify the exact document title and the "
        "specific section or clause being amended.\n"
        "2. CURRENT LANGUAGE: Quote or summarise the existing language that is being replaced "
        "or modified.\n"
        "3. PROPOSED NEW LANGUAGE: Provide the complete replacement text in precise, unambiguous "
        "policy language.\n"
        "4. REGULATORY REFERENCE: Cite the specific regulation, statute, standard, or guidance "
        "that necessitates this amendment (e.g., regulation name, article number, effective date).\n"
        "5. IMPLEMENTATION DEADLINE: State the date by which the amended language must be adopted "
        "and operationalised.\n"
        "6. APPROVAL AUTHORITY: Identify the role or body responsible for formally approving and "
        "ratifying this amendment.\n\n"
        "Write exclusively in formal policy language. Be precise, thorough, and unambiguous. "
        "Do not include conversational commentary or caveats outside the structured sections above."
    )

    def __init__(self):
        self.llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_HOST,
            temperature=0,
        )

    def generate_amendment(self, change: dict, section_text: str, doc_name: str) -> str:
        truncated_section = section_text[:2000]

        human_content = (
            f"Please draft a formal amendment for the following compliance change.\n\n"
            f"AFFECTED DOCUMENT: {doc_name}\n\n"
            f"CURRENT SECTION TEXT:\n{truncated_section}\n\n"
            f"CHANGE DETAILS:\n"
            f"  Section:     {change.get('section', 'N/A')}\n"
            f"  Change Type: {change.get('change_type', 'N/A')}\n"
            f"  Summary:     {change.get('summary', 'N/A')}\n"
            f"  New Text:    {change.get('new_text', 'N/A')}\n\n"
            "Generate the complete formal amendment language following all required sections."
        )

        messages = [
            SystemMessage(content=self.SYSTEM_PROMPT),
            HumanMessage(content=human_content),
        ]

        try:
            response = self.llm.invoke(messages)
            time.sleep(1)
            return response.content
        except Exception as error:
            return f"[Draft generation failed for {doc_name}: {error}]"
