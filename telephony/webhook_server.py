"""Flask server handling Twilio webhooks for call flow."""

import html
from pathlib import Path

from flask import Flask, request, Response

from bot.conversation_manager import (
    init_call,
    add_agent_turn,
    add_patient_turn,
    get_state,
    get_conversation,
    get_scenario,
    get_turn_count,
    get_transcript,
    cleanup_call,
)
from bot.llm_brain import generate_response, get_initial_message
from bot.scenario_generator import get_scenario as get_scenario_config
from config import WEBHOOK_BASE_URL
from telephony.twilio_client import download_recording

app = Flask(__name__)

# Paths
RECORDINGS_DIR = Path(__file__).resolve().parent.parent / "recordings"
TRANSCRIPTS_DIR = Path(__file__).resolve().parent.parent / "transcripts"
RECORDINGS_DIR.mkdir(exist_ok=True)
TRANSCRIPTS_DIR.mkdir(exist_ok=True)

# Limits
MAX_TURNS = 20  # Prevent infinite loops


def _twiml_say_and_gather(text: str, action_url: str) -> str:
    """Return TwiML that says text (Twilio TTS) then gathers speech. Say is recorded as outbound."""
    escaped = html.escape(text[:500])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice">{escaped}</Say>
    <Gather input="speech" action="{action_url}" speechTimeout="2" timeout="15" language="en-US"/>
    <Redirect>{action_url}</Redirect>
</Response>"""


def _twiml_hangup(message: str = "Thank you, goodbye.") -> str:
    """Return TwiML that says something and hangs up."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice">{message}</Say>
    <Hangup/>
</Response>"""


@app.route("/voice/connect", methods=["GET", "POST"])
def voice_connect():
    """
    Twilio calls this when the outbound call connects.
    Initializes conversation, plays first message, starts Gather loop.
    """
    call_sid = request.values.get("CallSid")
    scenario_name = request.values.get("scenario", "scheduling")

    scenario = get_scenario_config(scenario_name)
    init_call(call_sid, scenario)

    # Get and speak first message (Twilio Say - recorded as outbound)
    first_text = get_initial_message(scenario)
    add_patient_turn(call_sid, first_text)

    base_url = WEBHOOK_BASE_URL.rstrip("/")
    action_url = f"{base_url}/voice/gather"
    return Response(_twiml_say_and_gather(first_text, action_url), mimetype="application/xml")


@app.route("/voice/gather", methods=["POST"])
def voice_gather():
    """
    Twilio calls this when the agent stops speaking (Gather completes).
    Process agent speech, generate response, play it, gather again.
    """
    call_sid = request.values.get("CallSid")
    agent_text = request.values.get("SpeechResult", "").strip()

    state = get_state(call_sid)
    if not state:
        return Response(_twiml_hangup("Sorry, I lost the connection. Goodbye."), mimetype="application/xml")

    turn = get_turn_count(call_sid)
    if turn >= MAX_TURNS:
        return Response(_twiml_hangup("I think we've covered everything. Thank you, goodbye."), mimetype="application/xml")

    # Empty input (timeout, no speech)
    if not agent_text:
        agent_text = "[Agent said nothing or was inaudible]"

    add_agent_turn(call_sid, agent_text)

    # Generate and speak response (Twilio Say - recorded as outbound)
    conversation = get_conversation(call_sid)
    scenario = get_scenario(call_sid) or {}
    patient_text = generate_response(agent_text, conversation, scenario)
    add_patient_turn(call_sid, patient_text)

    base_url = WEBHOOK_BASE_URL.rstrip("/")
    action_url = f"{base_url}/voice/gather"
    return Response(_twiml_say_and_gather(patient_text, action_url), mimetype="application/xml")


@app.route("/voice/status", methods=["POST"])
def voice_status():
    """Twilio calls this when call status changes (e.g. completed). Save transcript."""
    call_sid = request.form.get("CallSid")
    status = request.form.get("CallStatus")

    if status == "completed" and call_sid:
        transcript = get_transcript(call_sid)
        if transcript:
            safe_sid = call_sid.replace("CA", "")[:12]
            transcript_path = TRANSCRIPTS_DIR / f"transcript_{safe_sid}.txt"
            transcript_path.write_text(transcript, encoding="utf-8")
            print(f"[Status] Saved transcript to {transcript_path}")
        cleanup_call(call_sid)
    return "", 200


@app.route("/voice/recording", methods=["POST"])
def voice_recording():
    """
    Twilio calls this when the recording is complete.
    Downloads the MP3 and saves it to recordings/.
    """
    recording_sid = request.form.get("RecordingSid")
    call_sid = request.form.get("CallSid")

    if not recording_sid:
        return "", 400

    safe_sid = (call_sid or recording_sid).replace("CA", "")[:12]
    output_path = RECORDINGS_DIR / f"call_{safe_sid}.mp3"

    if download_recording(recording_sid, str(output_path)):
        print(f"[Recording] Saved to {output_path}")
    else:
        print(f"[Recording] Failed to download {recording_sid}")

    return "", 200


@app.route("/health", methods=["GET"])
def health():
    """Health check for ngrok/tunnel verification."""
    return {"status": "ok"}, 200
