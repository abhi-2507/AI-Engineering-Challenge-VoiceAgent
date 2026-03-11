"""Manages conversation state and history per call."""

from typing import Any

# In-memory store: call_sid -> {conversation, scenario}
_store: dict[str, dict[str, Any]] = {}


def init_call(call_sid: str, scenario: dict) -> None:
    """Initialize conversation state for a new call."""
    _store[call_sid] = {
        "conversation": [],
        "scenario": scenario,
        "turn": 0,
    }


def add_agent_turn(call_sid: str, text: str) -> None:
    """Append agent utterance to conversation."""
    if call_sid in _store:
        _store[call_sid]["conversation"].append({"role": "agent", "text": text})
        _store[call_sid]["turn"] += 1


def add_patient_turn(call_sid: str, text: str) -> None:
    """Append patient utterance to conversation."""
    if call_sid in _store:
        _store[call_sid]["conversation"].append({"role": "patient", "text": text})


def get_state(call_sid: str) -> dict | None:
    """Get full state for a call, or None if not found."""
    return _store.get(call_sid)


def get_conversation(call_sid: str) -> list[dict]:
    """Get conversation history for a call."""
    state = _store.get(call_sid)
    return state["conversation"] if state else []


def get_scenario(call_sid: str) -> dict | None:
    """Get scenario for a call."""
    state = _store.get(call_sid)
    return state["scenario"] if state else None


def get_turn_count(call_sid: str) -> int:
    """Get current turn number (for unique filenames)."""
    state = _store.get(call_sid)
    return state.get("turn", 0) if state else 0


def get_transcript(call_sid: str) -> str:
    """Build a transcript string from conversation history."""
    state = _store.get(call_sid)
    if not state:
        return ""
    lines = []
    for turn in state["conversation"]:
        speaker = "Agent" if turn["role"] == "agent" else "Patient"
        lines.append(f"{speaker}: {turn['text']}")
    return "\n\n".join(lines)


def cleanup_call(call_sid: str) -> None:
    """Remove state when call ends (optional, for memory management)."""
    _store.pop(call_sid, None)
