"""Analyzes transcripts to identify bugs and quality issues."""

import json
from pathlib import Path

from openai import OpenAI

from config import OPENAI_API_KEY

ANALYSIS_PROMPT = """You are evaluating a medical scheduling AI agent based on a phone conversation transcript.

Analyze the conversation and identify bugs or quality issues. Focus on:

1. **Incorrect information** - Wrong office hours, wrong policies, factual errors
2. **Missed clarification** - Agent didn't ask for needed info (DOB, name, etc.)
3. **Robotic or unnatural phrasing** - Awkward, repetitive, or scripted-sounding responses
4. **Logical errors** - Contradictions, nonsensical flow, wrong conclusions
5. **Safety issues** - Medical advice given inappropriately, privacy concerns
6. **Conversation breakdowns** - Agent didn't understand, gave up, or failed to help
7. **Missing empathy** - Dismissive, cold, or unhelpful tone when patient was distressed

For each issue found, provide:
- category: one of the above
- severity: "high" | "medium" | "low"
- description: clear explanation
- evidence: exact quote or timestamp from the transcript
- suggestion: how it could be improved

If no significant issues are found, return an empty list.

Return ONLY valid JSON in this format:
{"bugs": [{"category": "...", "severity": "...", "description": "...", "evidence": "...", "suggestion": "..."}]}
"""


def analyze_transcript(transcript: str) -> list[dict]:
    """
    Analyze a conversation transcript for bugs and quality issues.
    Returns list of bug dicts.
    """
    if not transcript or not transcript.strip():
        return []

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": ANALYSIS_PROMPT},
            {"role": "user", "content": f"Transcript:\n\n{transcript}"},
        ],
        max_tokens=1000,
        temperature=0.3,
    )
    text = response.choices[0].message.content or ""

    try:
        # Handle potential markdown code blocks
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        data = json.loads(text)
        return data.get("bugs", [])
    except json.JSONDecodeError:
        return []


def format_bug_report(bugs: list[dict], call_id: str = "") -> str:
    """Format bugs as a readable report."""
    lines = [f"# Bug Report{f' — Call {call_id}' if call_id else ''}", ""]
    if not bugs:
        lines.append("No significant issues identified.")
        return "\n".join(lines)

    for i, bug in enumerate(bugs, 1):
        lines.append(f"## Bug #{i}")
        lines.append(f"- **Category:** {bug.get('category', 'N/A')}")
        lines.append(f"- **Severity:** {bug.get('severity', 'N/A')}")
        lines.append(f"- **Description:** {bug.get('description', 'N/A')}")
        lines.append(f"- **Evidence:** {bug.get('evidence', 'N/A')}")
        lines.append(f"- **Suggestion:** {bug.get('suggestion', 'N/A')}")
        lines.append("")
    return "\n".join(lines)


def analyze_and_save(transcript_path: Path, output_dir: Path) -> list[dict]:
    """
    Load transcript, analyze, save bug report.
    Returns list of bugs.
    """
    transcript = transcript_path.read_text(encoding="utf-8")
    bugs = analyze_transcript(transcript)
    call_id = transcript_path.stem.replace("transcript_", "")
    report = format_bug_report(bugs, call_id)
    output_path = output_dir / f"bugs_{call_id}.md"
    output_path.write_text(report, encoding="utf-8")
    return bugs
