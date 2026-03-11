"""Twilio client for outbound calls and recording management."""

import os
import shutil
import subprocess

import requests
from twilio.rest import Client

from config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
    WEBHOOK_BASE_URL,
    TEST_LINE,
)


def get_client() -> Client:
    """Return authenticated Twilio client."""
    return Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def initiate_call(scenario: str = "scheduling", webhook_path: str = "/voice/connect") -> str | None:
    """
    Initiate outbound call to the test line.
    Returns the Call SID if successful, None otherwise.
    """
    client = get_client()
    base = WEBHOOK_BASE_URL.rstrip("/")
    url = f"{base}{webhook_path}?scenario={scenario}"
    recording_callback = f"{base}/voice/recording"
    status_callback = f"{base}/voice/status"

    call = client.calls.create(
        to=TEST_LINE,
        from_=TWILIO_PHONE_NUMBER,
        url=url,
        record=True,
        recording_status_callback=recording_callback,
        recording_status_callback_event=["completed"],
        recording_channels="mono",
        recording_track="both",
        status_callback=status_callback,
        status_callback_event=["completed"],
        timeout=30,
    )
    return call.sid


def fetch_recording(recording_sid: str) -> dict:
    """Fetch recording metadata from Twilio."""
    client = get_client()
    recording = client.recordings(recording_sid).fetch()
    return {
        "sid": recording.sid,
        "duration": recording.duration,
        "uri": recording.uri,
        "uri_mp3": recording.uri.replace(".json", ".mp3"),
    }


def download_recording(recording_sid: str, output_path: str) -> bool:
    """
    Download recording as MP3. Dual-channel: left=agent, right=patient.
    If ffmpeg is installed, mixes both channels to mono so both are audible in playback.
    Otherwise saves raw file (use VLC and set audio to 'Stereo' to hear both channels).
    """
    client = get_client()
    recording = client.recordings(recording_sid).fetch()
    mp3_uri = f"https://api.twilio.com{recording.uri.replace('.json', '.mp3')}"
    auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    resp = requests.get(mp3_uri, auth=auth, timeout=60)
    if resp.status_code != 200:
        return False

    temp_path = output_path + ".tmp"
    with open(temp_path, "wb") as f:
        f.write(resp.content)

    # Mix dual-channel to mono with ffmpeg so both patient + agent are audible
    mixed_path = output_path + ".mixed"
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", temp_path, "-ac", "1", "-ab", "128k", mixed_path],
            capture_output=True,
            timeout=60,
        )
        if result.returncode == 0 and os.path.exists(mixed_path):
            os.remove(temp_path)
            shutil.move(mixed_path, output_path)
            return True
        if os.path.exists(mixed_path):
            os.remove(mixed_path)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

    # Fallback: save raw (install ffmpeg for mix: winget install Gyan.FFmpeg)
    try:
        shutil.move(temp_path, output_path)
    except OSError:
        shutil.copy2(temp_path, output_path)
        try:
            os.remove(temp_path)
        except OSError:
            pass
    return True
