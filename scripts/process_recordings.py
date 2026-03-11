"""
Process recordings: transcribe with Whisper, run bug analysis.

Use this for recordings that weren't processed during the call (e.g. if transcript
wasn't saved) or to get Whisper-based transcripts for comparison.

For each .mp3 in recordings/:
1. Transcribe with Whisper
2. Save transcript to transcripts/
3. Run bug analyzer
4. Save bug report to bug_reports/
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audio.transcriber import transcribe_file
from bot.bug_analyzer import analyze_transcript, format_bug_report


def main():
    parser = argparse.ArgumentParser(description="Transcribe recordings and run bug analysis")
    parser.add_argument(
        "--recordings-dir",
        default=Path(__file__).parent.parent / "recordings",
        type=Path,
        help="Directory containing MP3 recordings",
    )
    parser.add_argument(
        "--transcripts-dir",
        default=Path(__file__).parent.parent / "transcripts",
        type=Path,
        help="Output directory for transcripts",
    )
    parser.add_argument(
        "--bug-reports-dir",
        default=Path(__file__).parent.parent / "bug_reports",
        type=Path,
        help="Output directory for bug reports",
    )
    parser.add_argument(
        "--skip-transcribe",
        action="store_true",
        help="Skip Whisper transcription (use existing transcript files)",
    )
    args = parser.parse_args()

    recordings_dir = args.recordings_dir
    transcripts_dir = args.transcripts_dir
    bug_reports_dir = args.bug_reports_dir

    recordings_dir.mkdir(exist_ok=True)
    transcripts_dir.mkdir(exist_ok=True)
    bug_reports_dir.mkdir(exist_ok=True)

    mp3_files = list(recordings_dir.glob("*.mp3"))
    transcript_files = (
        list(recordings_dir.glob("transcript_*.txt"))
        + list(transcripts_dir.glob("transcript_*.txt"))
        + list(transcripts_dir.glob("whisper_*.txt"))
    )

    if not mp3_files and not transcript_files:
        print("No recordings (.mp3) or transcripts (.txt) found.")
        sys.exit(1)

    # Build call_id -> transcript mapping
    transcripts = {}
    for tf in sorted(transcript_files):
        call_id = tf.stem.replace("transcript_", "").replace("whisper_", "")
        # Prefer in-call transcript (has speaker labels) over Whisper
        if call_id not in transcripts or "transcript_" in tf.name:
            transcripts[call_id] = tf.read_text(encoding="utf-8")

    # Transcribe MP3s that don't have transcripts yet
    if not args.skip_transcribe:
        for mp3 in mp3_files:
            call_id = mp3.stem.replace("call_", "")
            if call_id in transcripts:
                print(f"Skipping {mp3.name} (transcript exists)")
                continue
            print(f"Transcribing {mp3.name}...")
            try:
                text = transcribe_file(mp3)
                transcripts[call_id] = text
                out_path = transcripts_dir / f"whisper_{call_id}.txt"
                out_path.write_text(text, encoding="utf-8")
                print(f"  Saved to {out_path}")
            except Exception as e:
                print(f"  Error: {e}")

    # Run bug analysis on each transcript
    for call_id, transcript in transcripts.items():
        if not transcript.strip():
            continue
        print(f"Analyzing transcript {call_id}...")
        bugs = analyze_transcript(transcript)
        report = format_bug_report(bugs, call_id)
        out_path = bug_reports_dir / f"bugs_{call_id}.md"
        out_path.write_text(report, encoding="utf-8")
        print(f"  Found {len(bugs)} issues, saved to {out_path}")

    print("Done.")


if __name__ == "__main__":
    main()
