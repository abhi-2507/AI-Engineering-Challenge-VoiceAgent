"""Post-call transcription via Whisper API."""

from pathlib import Path

from openai import OpenAI

from config import OPENAI_API_KEY


def transcribe_file(audio_path: str | Path) -> str:
    """
    Transcribe an audio file using OpenAI Whisper API.
    Returns the full transcript text.
    """
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    client = OpenAI(api_key=OPENAI_API_KEY)
    with open(path, "rb") as f:
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="text",
        )
    return response if isinstance(response, str) else getattr(response, "text", str(response))


def transcribe_with_timestamps(audio_path: str | Path) -> list[dict]:
    """
    Transcribe with word-level timestamps for potential diarization.
    Returns list of segments with start, end, text.
    """
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    client = OpenAI(api_key=OPENAI_API_KEY)
    with open(path, "rb") as f:
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )

    segments = []
    if hasattr(response, "segments") and response.segments:
        for seg in response.segments:
            segments.append({
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
                "text": seg.get("text", "").strip(),
            })
    return segments
