# Voice Bot — PGAI Athena Assessment

A patient simulator voice bot that calls the Athena AI agent test line (+1-805-439-8008), has real conversations, records calls, and identifies bugs. Built for the PGAI engineering assessment.

---

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Setup](#setup)
- [How to Run](#how-to-run)
- [Call Flow](#call-flow)
- [File Reference](#file-reference)
- [Scenarios](#scenarios)
- [Post-Call Processing](#post-call-processing)
- [Deliverables](#deliverables)
- [Troubleshooting](#troubleshooting)

---

## Overview

The bot simulates a patient calling a medical office. It:

1. **Initiates outbound calls** to the Athena test line via Twilio
2. **Conducts multi-turn conversations** — the agent speaks, Twilio captures it, our LLM generates a response, Twilio speaks it
3. **Records the full call** and saves it as MP3
4. **Builds transcripts** from in-call logs (Patient/Agent labels)
5. **Runs bug analysis** on transcripts using an LLM

---

## Requirements

```text
- Python 3.10+
- Twilio account (paid; trial accounts cannot call unverified numbers)
- OpenAI API key (for LLM + Whisper)
- ngrok (for exposing local server to Twilio)
```

---

## Setup

### 1. Clone and enter project

```bash
cd voice-bot
```

### 2. Create virtual environment

```bash
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `.env` and set:

| Variable | Description |
|----------|-------------|
| `TWILIO_ACCOUNT_SID` | From [Twilio Console](https://console.twilio.com) |
| `TWILIO_AUTH_TOKEN` | From Twilio Console |
| `TWILIO_PHONE_NUMBER` | Your Twilio number (E.164, e.g. +15551234567) |
| `OPENAI_API_KEY` | From [OpenAI Platform](https://platform.openai.com/api-keys) |
| `WEBHOOK_BASE_URL` | Your ngrok URL (set after step 5) |

### 5. Start ngrok

In a separate terminal:

```bash
ngrok http 5000
```

Copy the **HTTPS** URL (e.g. `https://abc123.ngrok-free.app`) and set in `.env`:

```text
WEBHOOK_BASE_URL=https://abc123.ngrok-free.app
```

---

## How to Run

You need **three terminals**:

| Terminal | Command | Purpose |
|----------|---------|---------|
| 1 | `python main.py` | Webhook server (must run first) |
| 2 | `ngrok http 5000` | Expose localhost to Twilio |
| 3 | `python scripts/run_call.py --scenario scheduling` | Initiate a call |

### Single call

```bash
# Terminal 1
python main.py

# Terminal 2
ngrok http 5000

# Terminal 3 (after ngrok is running and WEBHOOK_BASE_URL is set)
python scripts/run_call.py --scenario scheduling
```

### Batch run (10+ calls)

```bash
# With server and ngrok running:
python scripts/run_batch.py --count 10 --delay 120
```

---

## Call Flow

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CALL FLOW                                          │
└─────────────────────────────────────────────────────────────────────────────┘

1. run_call.py
   └─────────────► Twilio REST API: create call to +1-805-439-8008
                   (url=WEBHOOK_BASE_URL/voice/connect?scenario=X)

2. Call connects
   └─────────────► Twilio fetches TwiML from /voice/connect
                   └─► Load scenario, init conversation state
                   └─► Get first message (LLM)
                   └─► Return TwiML: <Say> + <Gather>

3. Bot speaks (Twilio Say)
   └─────────────► Agent hears patient message

4. Agent speaks
   └─────────────► Twilio <Gather> captures speech
   └─────────────► Twilio POSTs SpeechResult to /voice/gather

5. /voice/gather
   └─► Append agent text to conversation
   └─► LLM generates next patient response
   └─► Return TwiML: <Say> + <Gather>
   └─► Loop to step 3 until call ends or MAX_TURNS

6. Call ends
   └─► Twilio POSTs to /voice/status (status=completed)
       └─► Save transcript to transcripts/
   └─► Twilio POSTs to /voice/recording (when recording ready)
       └─► Download MP3 to recordings/
```

---

## File Reference

### Root

| File | Purpose |
|------|---------|
| `main.py` | Entry point. Starts Flask webhook server on port 5000. |
| `config.py` | Loads `.env`, exposes `TEST_LINE`, Twilio/OpenAI credentials, `WEBHOOK_BASE_URL`. |
| `.env.example` | Template for required environment variables. |

### `bot/` — Patient simulator

| File | Purpose |
|------|---------|
| `scenario_generator.py` | Defines patient profiles (name, DOB, intent, tone, insurance, notes). `get_scenario(name)` returns config; `get_all_scenario_names()` for batch. |
| `llm_brain.py` | Uses GPT-4o-mini to generate patient responses. `get_initial_message(scenario)` for first utterance; `generate_response(agent_text, conversation, scenario)` for turns. |
| `conversation_manager.py` | In-memory store: call_sid → {conversation, scenario, turn}. `init_call`, `add_agent_turn`, `add_patient_turn`, `get_transcript`, `cleanup_call`. |
| `bug_analyzer.py` | Runs LLM over transcript to find bugs (incorrect info, missed clarification, robotic phrasing, etc.). Returns structured JSON; `format_bug_report()` for markdown. |

### `telephony/` — Twilio

| File | Purpose |
|------|---------|
| `twilio_client.py` | `initiate_call(scenario)` — creates outbound call with recording. `download_recording(sid, path)` — fetches MP3 from Twilio. |
| `webhook_server.py` | Flask app. Routes: `/voice/connect` (call connects), `/voice/gather` (agent spoke), `/voice/status` (call ended), `/voice/recording` (recording ready), `/health`. |

### `audio/` — Voice I/O

| File | Purpose |
|------|---------|
| `tts_engine.py` | OpenAI/ElevenLabs TTS for generating audio files. (Not used in live calls; we use Twilio `<Say>`.) |
| `transcriber.py` | `transcribe_file(path)` — Whisper API for post-call transcription. |

### `scripts/` — CLI

| File | Purpose |
|------|---------|
| `run_call.py` | Initiates one call. `--scenario NAME` (default: scheduling). |
| `run_batch.py` | Runs `--count` calls (default 10) with `--delay` seconds between (default 120). Cycles through scenarios. |
| `process_recordings.py` | For each recording/transcript: transcribe with Whisper (if needed), run bug analyzer, save to `bug_reports/`. `--skip-transcribe` to use existing transcripts only. |

### Output directories

| Directory | Contents |
|-----------|----------|
| `recordings/` | MP3 files (`call_<sid>.mp3`). Full call audio with both sides. |
| `transcripts/` | Text files (`transcript_<sid>.txt`). Patient/Agent conversation from in-call logs. |
| `bug_reports/` | Markdown files (`bugs_<sid>.md`). Generated by `process_recordings.py`. |

---

## Scenarios

The following **12 scenarios** have call recordings and transcripts available:

```bash
python scripts/run_call.py --scenario scheduling
python scripts/run_call.py --scenario reschedule
python scripts/run_call.py --scenario cancel
python scripts/run_call.py --scenario refill
python scripts/run_call.py --scenario office_hours
python scripts/run_call.py --scenario insurance
python scripts/run_call.py --scenario urgent
python scripts/run_call.py --scenario billing
python scripts/run_call.py --scenario referral
python scripts/run_call.py --scenario lab_results
python scripts/run_call.py --scenario complaint
python scripts/run_call.py --scenario new_patient
```

| Scenario | Patient | Intent |
|----------|---------|--------|
| `scheduling` | Sarah Mitchell | Schedule new appointment |
| `reschedule` | James Chen | Reschedule existing appointment |
| `cancel` | Maria Garcia | Cancel appointment |
| `refill` | Robert Williams | Medication refill |
| `office_hours` | Emily Davis | Ask about hours and location |
| `insurance` | David Kim | Insurance verification |
| `confused` | Linda Thompson | Easily confused, asks for clarification |
| `urgent` | Michael Brown | Needs appointment ASAP |
| `billing` | Jennifer Walsh | Questions about a bill |
| `referral` | Thomas Reed | Referral to specialist |
| `lab_results` | Patricia Moore | Check if lab results are ready |
| `complaint` | Steven Clark | Complaint about service |
| `new_patient` | Amanda Foster | Register and schedule first visit |

### Example commands

```bash
python scripts/run_call.py --scenario scheduling
python scripts/run_call.py --scenario refill
python scripts/run_call.py --scenario complaint
```

---

## Post-Call Processing

After calls complete:

```bash
python scripts/process_recordings.py
```

This will:

1. Transcribe any MP3s without transcripts (Whisper)
2. Run bug analysis on each transcript
3. Save reports to `bug_reports/bugs_<sid>.md`

Options:

- `--skip-transcribe` — Use only existing transcripts (skip Whisper)
- `--recordings-dir`, `--transcripts-dir`, `--bug-reports-dir` — Override paths

---

## Deliverables

| Deliverable | Location |
|-------------|----------|
| Recordings (MP3) | `recordings/*.mp3` |
| Transcripts | `transcripts/*.txt` |
| Bug reports | `bug_reports/*.md` |
| Architecture | `architecture.md` |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Twilio cannot reach localhost" | Start ngrok, set `WEBHOOK_BASE_URL` to ngrok URL. |
| "Number is unverified" | Upgrade Twilio to paid account. Trial accounts can only call verified numbers. |
| "Incorrect API key" | Check `OPENAI_API_KEY` in `.env`; no spaces or quotes. |
| Only hear agent in recording | Recording uses Twilio `<Say>` (not `<Play>`). Both sides should be audible with mono recording. |
| No `/voice/gather` requests | Agent may not be speaking, or speech recognition may be failing. Check ngrok logs. |
