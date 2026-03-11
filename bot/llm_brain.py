"""LLM-powered patient simulator - generates natural responses."""

from openai import OpenAI

from config import OPENAI_API_KEY


SYSTEM_PROMPT = """You are a patient calling a medical office. You are having a real phone conversation.

Rules:
- Keep responses SHORT (1-3 sentences). This is spoken, not written.
- Speak naturally: use contractions, occasional "um" or "oh", ask for clarification if needed.
- Stay in character with the given scenario.
- If the agent asks for information (name, DOB, etc.), provide it.
- If confused, say so. If the agent is helpful, acknowledge it.
- Do NOT write stage directions or labels. Output ONLY what the patient would say out loud.
"""


def _build_user_prompt(agent_text: str, scenario: dict, conversation: list[dict]) -> str:
    """Build the user prompt with context."""
    parts = [
        f"## Your character",
        f"- Name: {scenario.get('name', 'Unknown')}",
        f"- DOB: {scenario.get('dob', 'Unknown')}",
        f"- Insurance: {scenario.get('insurance', 'Unknown')}",
        f"- Intent: {scenario.get('intent', 'general inquiry')}",
        f"- Tone: {scenario.get('tone', 'neutral')}",
        "",
    ]
    if scenario.get("notes"):
        parts.append(f"- Notes: {scenario['notes']}")
        parts.append("")

    if conversation:
        parts.append("## Conversation so far")
        for turn in conversation:
            role = "Agent" if turn["role"] == "agent" else "You"
            parts.append(f"{role}: {turn['text']}")
        parts.append("")

    parts.append("## What the agent just said")
    parts.append(agent_text)
    parts.append("")
    parts.append("## Your response (what you say next, nothing else):")
    return "\n".join(parts)


def generate_response(
    agent_text: str,
    conversation: list[dict],
    scenario: dict,
    model: str = "gpt-4o-mini",
) -> str:
    """
    Generate the patient's next response given what the agent said.
    Returns plain text to be spoken.
    """
    if not agent_text or not agent_text.strip():
        return "Hello? Are you there? I'd like to get some help please."

    client = OpenAI(api_key=OPENAI_API_KEY)
    user_prompt = _build_user_prompt(agent_text, scenario, conversation)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=150,
        temperature=0.8,
    )
    text = response.choices[0].message.content or ""
    return text.strip()


def get_initial_message(scenario: dict) -> str:
    """Get the first thing the patient says when the call connects."""
    intent = scenario.get("intent", "get help")
    name = scenario.get("name", "")
    return f"Hi, this is {name}. I'm calling because I'd like to {intent}. Can you help me?"
