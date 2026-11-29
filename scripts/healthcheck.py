"""Container-local health check; exposes no operational or credential data."""
from __future__ import annotations

import json
import os
import sys
from urllib.request import Request, urlopen


def main() -> int:
    port = os.environ.get("PORT", "8765")
    if not port.isdigit() or not 1 <= int(port) <= 65535:
        return 1
    request = Request(
        f"http://127.0.0.1:{int(port)}/api/health",
        headers={"Host": f"127.0.0.1:{int(port)}", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=3) as response:
            if response.status != 200:
                return 1
            payload = json.loads(response.read(8192))
        if (payload.get("service") != "wi-mission-control"
                or payload.get("history_chain_valid") is not True):
            return 1
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
