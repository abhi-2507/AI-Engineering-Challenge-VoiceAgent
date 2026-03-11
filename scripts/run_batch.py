"""
Run a batch of test calls across different scenarios.

Spaces out calls to avoid overwhelming the system. Run the webhook server
(python main.py) in another terminal before running this script.
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.scenario_generator import get_all_scenario_names
from config import WEBHOOK_BASE_URL, TEST_LINE
from telephony.twilio_client import initiate_call


def main():
    parser = argparse.ArgumentParser(description="Run batch of test calls")
    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="Minimum number of calls (default: 10)",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=120,
        help="Seconds between calls (default: 120)",
    )
    args = parser.parse_args()

    if "localhost" in WEBHOOK_BASE_URL and "ngrok" not in WEBHOOK_BASE_URL:
        print("ERROR: WEBHOOK_BASE_URL must be a public URL (e.g. ngrok).")
        print("Twilio cannot reach localhost.")
        sys.exit(1)

    scenarios = get_all_scenario_names()
    call_count = 0
    scenario_index = 0

    print(f"Batch run: {args.count} calls minimum, {args.delay}s between calls")
    print(f"Target: {TEST_LINE}")
    print("Ensure webhook server is running: python main.py")
    print("-" * 50)

    while call_count < args.count:
        scenario = scenarios[scenario_index % len(scenarios)]
        scenario_index += 1

        print(f"\n[{call_count + 1}/{args.count}] Initiating call (scenario: {scenario})...")
        call_sid = initiate_call(scenario=scenario)
        if call_sid:
            print(f"  Call SID: {call_sid}")
            call_count += 1
        else:
            print("  Failed. Check Twilio credentials.")

        if call_count < args.count:
            print(f"  Waiting {args.delay}s before next call...")
            time.sleep(args.delay)

    print(f"\nDone. {call_count} calls initiated.")
    print("Recordings will appear in recordings/ when calls complete.")
    print("Run 'python scripts/process_recordings.py' to transcribe and analyze.")
