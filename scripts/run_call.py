"""Script to initiate a test call with a given scenario."""

import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import WEBHOOK_BASE_URL, TEST_LINE
from telephony.twilio_client import initiate_call


def main():
    parser = argparse.ArgumentParser(description="Initiate a test call to the Athena agent")
    parser.add_argument(
        "--scenario",
        default="scheduling",
        help="Scenario name (Phase 1: ignored, uses static greeting)",
    )
    args = parser.parse_args()

    if "localhost" in WEBHOOK_BASE_URL and "ngrok" not in WEBHOOK_BASE_URL:
        print("WARNING: WEBHOOK_BASE_URL appears to be localhost.")
        print("Twilio cannot reach localhost. Use ngrok: ngrok http 5000")
        print("Then set WEBHOOK_BASE_URL=https://xxxx.ngrok-free.app in .env")
        response = input("Continue anyway? [y/N]: ")
        if response.lower() != "y":
            sys.exit(1)

    print(f"Initiating call to {TEST_LINE} (scenario: {args.scenario})...")
    call_sid = initiate_call(scenario=args.scenario)
    if call_sid:
        print(f"Call started. SID: {call_sid}")
        print("Ensure the webhook server is running: python main.py")
    else:
        print("Failed to initiate call. Check Twilio credentials.")
        sys.exit(1)


if __name__ == "__main__":
    main()
