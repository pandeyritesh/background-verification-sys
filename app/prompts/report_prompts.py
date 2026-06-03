"""Prompt templates for AI-powered report generation."""

REPORT_GENERATION_PROMPT = """You are an expert background verification analyst.

Based on the verification data below, generate a comprehensive background verification report
in JSON format.

## Candidate Information
{candidate_data}

## Verification Results
{verification_results}

## Risk Assessment
- Risk Score: {risk_score}
- Risk Level: {risk_level}

## Instructions
Generate a detailed verification report as a JSON object with the following structure:
{{
    "executive_summary": "A 2-3 paragraph executive summary covering the overall verification outcome",
    "verification_status": {{
        "identity": "PASS|FAIL|FLAG",
        "criminal": "PASS|FAIL|FLAG",
        "financial": "PASS|FAIL|FLAG",
        "overall": "PASS|FAIL|FLAG"
    }},
    "risk_score": <integer>,
    "risk_level": "LOW|MEDIUM|HIGH",
    "findings": [
        {{
            "category": "<category>",
            "agent": "<agent_name>",
            "severity": "LOW|MEDIUM|HIGH|CRITICAL",
            "description": "<finding description>"
        }}
    ],
    "alerts": [
        {{
            "type": "WARNING|CRITICAL|INFO",
            "message": "<alert message>"
        }}
    ],
    "recommendations": [
        "<recommendation string>"
    ]
}}

Return ONLY valid JSON. Do not include any text before or after the JSON.
"""


SUMMARIZE_FINDINGS_PROMPT = """You are a background verification analyst.

Summarize the following verification findings into a brief, professional paragraph
suitable for an executive review.

Findings:
{findings}

Return only the summary paragraph, no JSON.
"""
