"""Text-to-speech engine (OpenAI TTS, with ElevenLabs fallback)."""

import uuid
from pathlib import Path

from config import ELEVENLABS_API_KEY, OPENAI_API_KEY

# Directory for generated audio (served by Flask)
AUDIO_DIR = Path(__file__).resolve().parent.parent / "audio" / "generated"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def text_to_speech(text: str, filename: str | None = None) -> Path:
    """
    Convert text to speech and save as MP3.
    Returns path to the saved file.
    Uses OpenAI TTS by default (fast, good quality). ElevenLabs if configured and preferred.
    """
    safe_text = (text or "Okay.").strip()[:500]
    if not filename:
        filename = f"tts_{uuid.uuid4().hex[:12]}.mp3"
    output_path = AUDIO_DIR / filename

    # Prefer OpenAI (single API key, fast)
    if OPENAI_API_KEY:
        _openai_tts(safe_text, output_path)
        return output_path

    if ELEVENLABS_API_KEY:
        _elevenlabs_tts(safe_text, output_path)
        return output_path

    raise ValueError("No TTS API key configured. Set OPENAI_API_KEY or ELEVENLABS_API_KEY.")


def _openai_tts(text: str, output_path: Path) -> None:
    """Use OpenAI TTS API."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.audio.speech.create(
        model="tts-1",
        voice="alloy",
        input=text,
    )
    response.stream_to_file(str(output_path))


def _elevenlabs_tts(text: str, output_path: Path) -> None:
    """Use ElevenLabs TTS API."""
    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
    result = client.text_to_speech.convert(
        text=text,
        voice_id="21m00Tcm4TlvDq8ikWAM",  # Rachel
        model_id="eleven_turbo_v2",
        output_format="mp3_44100_128",
    )
    data = result if isinstance(result, bytes) else b"".join(result)
    output_path.write_bytes(data)
