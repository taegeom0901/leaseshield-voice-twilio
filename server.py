#!/usr/bin/env python3
"""LeaseShield Voice — run the server.

    python3 server.py            # http://localhost:8080
    PORT=9000 python3 server.py

No environment variables are required. Add Twilio credentials to place real
calls, and a vision key to read arbitrary contract photos instead of the
bundled demo scans.
"""

from __future__ import annotations

import os

from aiohttp import web

from src.http_api import create_app
from src.ocr import capabilities


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    app = create_app()
    caps = capabilities()
    print("LeaseShield Voice")
    print(f"  http://localhost:{port}")
    print(f"  vision reader : {caps['vision'] or 'not configured (bundled scans + local OCR still work)'}")
    print(f"  local OCR     : {'ready' if caps['local_ocr'] else 'not installed'}")
    print(f"  Twilio        : {'configured' if os.environ.get('TWILIO_ACCOUNT_SID') else 'simulation only'}")
    web.run_app(app, host="0.0.0.0", port=port, print=None)


if __name__ == "__main__":
    main()
