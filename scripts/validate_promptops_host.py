#!/usr/bin/env python3
"""Static AST guard for the PromptOps trusted-host authorization boundary."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = Path("src/wi/promptops_governance.py")
HOST_ADAPTER = Path("src/wi/promptops_host.py")
TESTS = Path("tests/test_promptops_host.py")

REGISTRY_WRITES = {
    "save_context_snapshot",
    "pin_effective_bundle",
    "create_proposal",
    "record_evaluation",
}
HOST_WRITES = {
    "save_context_snapshot",
    "pin_effective_bundle",
    "create_proposal",
}
FORBIDDEN_HOST_METHODS = {
    "approve_prompt",
    "activate_prompt",
    "rollback_prompt",
    "evaluate_prompt",
    "execute_tool",
    "dispatch_agent",
}
FORBIDDEN_IMPORT_ROOTS = {
    "subprocess",
    "socket",
    "requests",
    "httpx",
    "urllib",
    "ctypes",
}


def _load_ast(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _class_node(tree: ast.Module, name: str) -> ast.ClassDef | None:
    return next(
        (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name),
        None,
    )


def _methods(node: ast.ClassDef) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    return {
        item.name: item
        for item in node.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _has_call(function: ast.AST, method: str, required_keywords: set[str]) -> bool:
    for node in ast.walk(function):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr != method:
            continue
        parent = node.func.value
        if not (
            isinstance(parent, ast.Attribute)
            and parent.attr == "registry"
            and isinstance(parent.value, ast.Name)
            and parent.value.id == "self"
        ):
            continue
        if required_keywords <= {item.arg for item in node.keywords if item.arg}:
            return True
    return False


def _imports(tree: ast.Module) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0])
    return roots


def audit(root: Path) -> dict[str, Any]:
    errors: list[str] = []
    paths = [root / GOVERNANCE, root / HOST_ADAPTER, root / TESTS]
    for path in paths:
        if not path.is_file():
            errors.append(f"required PromptOps host file is missing: {path.relative_to(root)}")
    if errors:
        return {"status": "FAIL", "errors": errors}

    try:
        governance_tree, host_tree, test_tree = (_load_ast(path) for path in paths)
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        return {"status": "FAIL", "errors": [f"Python AST parse failed: {exc}"]}

    registry = _class_node(governance_tree, "PromptOpsRegistry")
    host = _class_node(host_tree, "PromptOpsHostAdapter")
    if registry is None:
        errors.append("PromptOpsRegistry class is missing")
    if host is None:
        errors.append("PromptOpsHostAdapter class is missing")

    if registry is not None:
        methods = _methods(registry)
        for name in sorted(REGISTRY_WRITES):
            method = methods.get(name)
            if method is None:
                errors.append(f"PromptOpsRegistry.{name} is missing")
                continue
            keyword_names = {arg.arg for arg in method.args.kwonlyargs}
            if not {"owner_sessions", "owner_token"} <= keyword_names:
                errors.append(f"PromptOpsRegistry.{name} must accept Owner session authority and token")
            if not any(
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and call.func.attr == "_authenticate_owner_in_transaction"
                for call in ast.walk(method)
            ):
                errors.append(f"PromptOpsRegistry.{name} does not verify Owner identity in its write transaction")

        auth_helper = methods.get("_authenticate_owner_in_transaction")
        if auth_helper is None or not any(
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "verify"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in ast.walk(auth_helper)
        ):
            errors.append("registry Owner verification must use the active SQLite transaction")

    if host is not None:
        methods = _methods(host)
        public_methods = {name for name in methods if not name.startswith("_")}
        expected_public = {"capture_context", "pin_effective_bundle", "submit_change_proposal"}
        if public_methods != expected_public:
            errors.append(
                "PromptOpsHostAdapter public methods must remain exactly "
                + ", ".join(sorted(expected_public))
            )
        forbidden = sorted(set(methods) & FORBIDDEN_HOST_METHODS)
        if forbidden:
            errors.append("host adapter exposes forbidden lifecycle/tool methods: " + ", ".join(forbidden))
        if not any(
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "verify"
            for call in ast.walk(host)
        ):
            errors.append("host adapter does not verify Owner sessions")
        capture = methods.get("capture_context")
        if capture is None or not any(
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "locked_observation"
            and isinstance(call.func.value, ast.Attribute)
            and call.func.value.attr == "inspector"
            for call in ast.walk(capture)
        ):
            errors.append("context capture must use the trusted inspector's locked observation")
        if not any(
            isinstance(node, ast.Attribute) and node.attr == "is_clean"
            for node in ast.walk(host)
        ):
            errors.append("context capture must reject non-clean repository observations")
        for method in sorted(HOST_WRITES):
            if not any(_has_call(fn, method, {"owner_sessions", "owner_token"}) for fn in methods.values()):
                errors.append(f"host adapter does not route {method} through authenticated registry writes")

    forbidden_imports = sorted(_imports(host_tree) & FORBIDDEN_IMPORT_ROOTS)
    if forbidden_imports:
        errors.append("host adapter imports disallowed network/process modules: " + ", ".join(forbidden_imports))

    test_class = _class_node(test_tree, "PromptOpsHostAdapterTests")
    if test_class is None:
        errors.append("PromptOpsHostAdapterTests is missing")

    return {
        "status": "FAIL" if errors else "PASS",
        "errors": errors,
        "summary": {
            "registry_write_methods": sorted(REGISTRY_WRITES),
            "host_write_methods": sorted(HOST_WRITES),
            "host_public_methods": sorted(
                name for name in _methods(host) if not name.startswith("_")
            ) if host else [],
            "test_module_parsed": True,
            "behavioral_tests_executed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = audit(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
