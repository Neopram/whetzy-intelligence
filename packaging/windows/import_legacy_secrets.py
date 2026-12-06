"""Console-only helper for one-time legacy WI DPAPI migration."""
from __future__ import annotations

import argparse
import json
import sys

VERSION = "0.1.0-alpha.1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WI legacy Owner-secret migration helper")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--import-legacy-secrets", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        print(VERSION)
        return 0
    if not args.import_legacy_secrets:
        parser.error("Use --import-legacy-secrets to read the migration payload from standard input.")

    payload = sys.stdin.read(16385)
    if len(payload) > 16384:
        raise ValueError("Legacy secret import payload exceeds its size limit.")
    value = json.loads(payload)
    expected = {"owner_access_token", "owner_session_secret"}
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError("Legacy import must contain exactly the two WI bootstrap secrets.")
    for key in expected:
        secret = value[key]
        if not isinstance(secret, str) or len(secret.encode("utf-8")) < 32:
            raise ValueError("Both legacy secrets must contain at least 32 bytes.")

    from wi.windows_desktop import AppPaths, CurrentUserDPAPIStore, ensure_directories

    paths = AppPaths.resolve()
    store = CurrentUserDPAPIStore(paths.secrets)
    if store._path("owner_access_token").exists() or store._path("owner_session_secret").exists():
        raise RuntimeError("The native desktop DPAPI store already exists; refusing to overwrite it.")

    ensure_directories(paths)
    store.write("owner_access_token", value["owner_access_token"])
    store.write("owner_session_secret", value["owner_session_secret"])
    if store.status()["status"] != "READY":
        raise RuntimeError("Imported DPAPI store failed its decryptability check.")

    print("LEGACY_OWNER_SECRETS_IMPORTED; source files were not changed or deleted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
