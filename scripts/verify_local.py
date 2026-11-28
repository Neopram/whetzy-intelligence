"""Backward-compatible entry point for the unified WI local verifier.

Run from the repository root with:
    python scripts/verify_local.py
"""
from verify_wi import main


if __name__ == "__main__":
    raise SystemExit(main())
