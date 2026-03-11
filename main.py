"""Entry point - starts webhook server for Twilio callbacks."""

import os

from telephony.webhook_server import app

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
