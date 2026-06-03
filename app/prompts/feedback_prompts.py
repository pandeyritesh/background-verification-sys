"""Prompt templates for feedback classification."""

FEEDBACK_CLASSIFICATION_PROMPT = """You are a background verification system assistant.

A user has provided the following feedback about a verification result.
Your task is to determine which verification agent(s) are affected and need to be re-executed.

## Available Agents
{agent_list}

## User Feedback
\"{feedback}\"

## Instructions
1. Analyze the feedback carefully.
2. Determine which specific agents are impacted by the feedback.
3. Return a JSON object with exactly this structure:

{{
    "affected_agents": ["AgentName1", "AgentName2"]
}}

Rules:
- Only include agents from the available agents list above.
- If the feedback mentions address issues, include both AddressVerificationAgent AND AddressHistoryVerificationAgent.
- If the feedback mentions identity or name issues, include NameValidationAgent.
- If the feedback mentions criminal record issues, include the relevant criminal agents.
- If the feedback mentions financial issues, include the relevant financial agents.
- If you cannot determine which agents are affected, return an empty array.

Return ONLY valid JSON.
"""
