"""
Change Detection Agent — Semantic Diff
────────────────────────────────────────
Fine-grained semantic diff within a clause.
Highlights specific sentences or values that changed.
Uses direct embedding comparison (no LLM needed for this layer).
"""
import re
from core.retriever import embed_text
from utils.logger import get_logger
import numpy as np

logger = get_logger("semantic_diff")


def cosine_sim(a, b):
    a, b = np.array(a), np.array(b)
    n = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / n) if n > 0 else 0.0


def split_sentences(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 15]


def sentence_level_diff(prev_text: str, curr_text: str) -> list[dict]:
    """
    Compare sentences between prev and curr text.
    Returns: [{type: changed|added|removed, prev_sentence, curr_sentence, similarity}]
    """
    prev_sentences = split_sentences(prev_text)
    curr_sentences = split_sentences(curr_text)

    if not prev_sentences or not curr_sentences:
        return []

    # Embed all sentences
    try:
        all_texts = prev_sentences + curr_sentences
        # Embed one by one (small volume)
        prev_embeddings = [embed_text(s) for s in prev_sentences]
        curr_embeddings = [embed_text(s) for s in curr_sentences]
    except Exception as e:
        logger.warning(f"Sentence embedding failed: {e}")
        return []

    diffs = []
    matched_curr = set()

    for i, (prev_sent, prev_emb) in enumerate(zip(prev_sentences, prev_embeddings)):
        best_sim = 0.0
        best_j = -1

        for j, (curr_sent, curr_emb) in enumerate(zip(curr_sentences, curr_embeddings)):
            if j in matched_curr:
                continue
            sim = cosine_sim(prev_emb, curr_emb)
            if sim > best_sim:
                best_sim = sim
                best_j = j

        if best_j == -1 or best_sim < 0.70:
            diffs.append({
                "type": "removed",
                "prev_sentence": prev_sent,
                "curr_sentence": None,
                "similarity": 0.0,
            })
        elif best_sim < 0.90:
            matched_curr.add(best_j)
            diffs.append({
                "type": "changed",
                "prev_sentence": prev_sent,
                "curr_sentence": curr_sentences[best_j],
                "similarity": round(best_sim, 4),
            })
        else:
            matched_curr.add(best_j)  # unchanged

    # Find new sentences in curr not matched
    for j, curr_sent in enumerate(curr_sentences):
        if j not in matched_curr:
            diffs.append({
                "type": "added",
                "prev_sentence": None,
                "curr_sentence": curr_sent,
                "similarity": 0.0,
            })

    return diffs


def extract_numerical_changes(prev_text: str, curr_text: str) -> list[dict]:
    """
    Extract specific numerical value changes (percentages, amounts, limits).
    Pattern: find numbers and compare them.
    """
    num_pattern = re.compile(r"(\d+(?:\.\d+)?)\s*(%|percent|lakh|crore|Rs\.?|₹|days?|months?)")
    prev_nums = num_pattern.findall(prev_text)
    curr_nums = num_pattern.findall(curr_text)

    changes = []
    for (p_val, p_unit), (c_val, c_unit) in zip(prev_nums, curr_nums):
        if p_val != c_val and p_unit.lower() == c_unit.lower():
            changes.append({
                "before": f"{p_val} {p_unit}",
                "after": f"{c_val} {c_unit}",
            })
    return changes