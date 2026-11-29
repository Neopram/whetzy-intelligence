#!/usr/bin/env python3
"""Import one GitHub App private key into the current-user Windows DPAPI vault.

The private key is read from a local file, encrypted immediately, and never printed.
The source file is deliberately not deleted or modified by this command.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def _validate_unencrypted_rsa_private_key(value: bytes) -> None:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional WI GitHub App dependency first: pip install -e '.[github-app]'"
        ) from exc
    try:
        key = serialization.load_pem_private_key(value, password=None)
    except Exception as exc:
        raise ValueError("The source file is not a valid unencrypted PEM private key") from exc
    if not isinstance(key, rsa.RSAPrivateKey) or key.key_size < 2048:
        raise ValueError("GitHub App private key must be RSA with at least 2048 bits")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Store a GitHub App private key in the WI DPAPI vault.")
    parser.add_argument("--key-file", required=True, help="Local PEM file path; key contents are never an argument.")
    parser.add_argument("--vault-path", required=True, help="Dedicated WI credential vault JSON path.")
    parser.add_argument("--secret-id", default="whetzy-github-app-private-key")
    parser.add_argument("--replace-existing", action="store_true")
    args = parser.parse_args(argv)

    if os.name != "nt":
        parser.error("This import operation is Windows-only because it uses current-user DPAPI.")
    key_path = Path(args.key_file).expanduser().resolve(strict=True)
    if not key_path.is_file():
        parser.error("--key-file must refer to a regular file")
    if key_path.stat().st_size <= 0 or key_path.stat().st_size > 64 * 1024:
        parser.error("Private key file must be between 1 byte and 64 KiB")

    key_bytes = key_path.read_bytes()
    _validate_unencrypted_rsa_private_key(key_bytes)

    repository_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repository_root / "src"))
    from wi.windows_dpapi import WindowsDPAPICredentialVault

    vault_path = Path(args.vault_path).expanduser().resolve()
    vault = WindowsDPAPICredentialVault(vault_path)
    receipt = vault.put_secret(
        args.secret_id,
        key_bytes,
        replace_existing=args.replace_existing,
    )
    recovered = vault.get_secret(args.secret_id)
    if recovered != key_bytes:
        raise RuntimeError("DPAPI vault read-back verification failed")
    print(
        f"Stored and verified secret reference '{receipt['secret_id']}' "
        f"in the current-user DPAPI vault."
    )
    print("Private key contents were not printed. The original source file was not deleted.")
    print("Keep the vault file and its parent directory restricted to this Windows user.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"WI credential import failed: {exc}", file=sys.stderr)
        raise SystemExit(2)
