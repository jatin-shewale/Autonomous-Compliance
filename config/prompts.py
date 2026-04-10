CHANGE_DETECTION_PROMPT = """
You are a regulatory compliance expert analyzing RBI (Reserve Bank of India) circulars.

You will be given:
1. A PREVIOUS clause/section from an RBI document
2. A CURRENT clause/section from an updated RBI document

Your job is to identify what SPECIFICALLY changed.

PREVIOUS CLAUSE:
{previous_text}

CURRENT CLAUSE:
{current_text}

SOURCE REFERENCE:
Document: {document_name}
Page: {page_number}
Clause: {clause_id}

Respond ONLY in this exact JSON format (no markdown, no extra text):
{{
  "has_change": true/false,
  "change_type": "numerical_change|policy_addition|policy_removal|terminology_change|date_change|none",
  "what_changed": "specific description of the change",
  "before_value": "the old specific value or rule",
  "after_value": "the new specific value or rule",
  "source_page": "{page_number}",
  "source_clause": "{clause_id}",
  "confidence": 0.0-1.0
}}
"""

IMPACT_ANALYSIS_PROMPT = """
You are a senior banking compliance analyst.

A regulatory change has been detected in an RBI circular. Analyze its business impact.

REGULATORY CHANGE:
{change_description}

SOURCE: {source_reference}

COMPANY BUSINESS DOMAINS: Lending, KYC, Payments, Deposits, Forex, Capital Management

Respond ONLY in this exact JSON format (no markdown, no extra text):
{{
  "affected_domains": ["list", "of", "affected", "business", "domains"],
  "severity": "HIGH|MEDIUM|LOW",
  "financial_impact": "specific estimated financial impact description",
  "operational_changes_required": ["list", "of", "operational", "changes"],
  "deadline": "compliance deadline if mentioned, else 'Not specified'",
  "risk_if_ignored": "description of risk if not complied",
  "confidence": 0.0-1.0
}}
"""

POLICY_DRAFT_PROMPT = """
You are a legal and compliance policy writer for an Indian bank.

Based on this regulatory change, generate a professional policy update.

REGULATORY CHANGE:
{change_description}

OLD POLICY TEXT (if available):
{old_policy}

RBI SOURCE:
{source_reference}

Write a formal policy update that:
1. References the RBI circular explicitly
2. States the old rule and the new rule clearly
3. Is ready for a compliance officer to review and implement
4. Uses professional banking/legal language

Format your response as:
POLICY UPDATE MEMO
==================
Subject: [subject line]
Effective Date: [date]
RBI Reference: [source]

OLD POLICY:
[old policy text]

REVISED POLICY:
[new policy text]

RATIONALE:
[why this change is required]

ACTION REQUIRED BY:
[departments that need to act]
"""

CEO_REPORT_PROMPT = """
You are a chief risk officer preparing an executive briefing for the CEO.

Summarize these regulatory changes and their business impact in a concise, action-oriented format.

CHANGES DETECTED:
{changes_summary}

IMPACT ANALYSIS:
{impact_summary}

Write a CEO-level briefing (max 400 words) that:
1. Opens with a risk alert level (CRITICAL/HIGH/MEDIUM/LOW)
2. States what changed in plain English (no jargon)
3. States the business impact in rupee terms if possible
4. Lists the top 3 immediate actions required
5. States the compliance deadline

Be direct. CEOs don't want fluff.
"""

VALIDATION_PROMPT = """
You are a strict fact-checker for regulatory compliance documents.

Check if this AI-generated output is accurately grounded in the source text provided.

AI GENERATED OUTPUT:
{generated_output}

SOURCE TEXT (ground truth):
{source_chunks}

Check for:
1. Any claims NOT supported by the source text (hallucinations)
2. Any numbers/dates that differ from source
3. Any regulatory requirements stated that aren't in the source

Respond ONLY in this exact JSON format:
{{
  "is_valid": true/false,
  "hallucinations_found": ["list any false claims"],
  "unsupported_claims": ["claims not in source"],
  "confidence": 0.0-1.0,
  "verdict": "PASS|FAIL|PARTIAL",
  "corrected_claims": {{}}
}}
"""

CLAUSE_EXTRACTION_PROMPT = """
You are parsing an RBI regulatory document.

Extract all clauses/sections from this text. Each clause should be identified by its number or heading.

TEXT:
{text}

Respond ONLY as a JSON array (no markdown):
[
  {{
    "clause_id": "1.1",
    "heading": "clause heading",
    "content": "full clause text",
    "page": 1
  }}
]
"""