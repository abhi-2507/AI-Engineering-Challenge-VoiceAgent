# Architecture

## Overview

The voice bot is a turn-based conversational system that calls the Athena test line, simulates a patient using an LLM, speaks via TTS, and records the full conversation. The flow:

1. **Initiate call** — Twilio REST API places an outbound call to +1-805-439-8008
2. **Connect** — When the call connects, our webhook returns TwiML: play the patient's first message (TTS) and start `<Gather input="speech">` to capture the agent
3. **Turn loop** — When the agent stops speaking, Twilio POSTs the transcription to our webhook. We send it to the LLM, generate a response, convert to speech, and return TwiML that plays our response and gathers again
4. **Recording** — Twilio records the entire call. When complete, it POSTs to our recording callback; we download the MP3
5. **Transcript** — We build the transcript from in-call logs (agent from Twilio SpeechResult, patient from our LLM output). When the call ends, we save it
6. **Bug analysis** — Post-call, we run an LLM over the transcript to identify issues

## Key Design Choices

**Twilio** — Chosen for reliable programmable voice, outbound calls, built-in recording, and speech recognition in `<Gather>`. The 15-second webhook timeout is tight but manageable with gpt-4o-mini and OpenAI TTS.

**Turn-based (not streaming)** — We use `<Gather>` to capture agent speech in chunks rather than Twilio Media Streams. Simpler to implement, fits the 6–12 hour scope, and produces coherent conversations. Streaming would allow lower latency and overlap handling but adds complexity.

**Post-call transcription** — Whisper is used for the transcript deliverable when we need a fallback (e.g. missing in-call transcript). The primary transcript comes from our in-call logs, which have clear Patient/Agent labels.

**OpenAI TTS** — Default choice for speed and a single API key. ElevenLabs is supported as an optional fallback for more natural voice.

**In-memory state** — Conversation history is stored in a dict keyed by Call SID. Sufficient for 10+ concurrent calls during assessment. For production, Redis or similar would be used.
