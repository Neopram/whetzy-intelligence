#!/usr/bin/env python3
"""Static AST guard for the PromptOps host, Git provenance and reviewer-evaluation boundary."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = Path("src/wi/promptops_governance.py")
HOST_ADAPTER = Path("src/wi/promptops_host.py")
GIT_INSPECTOR = Path("src/wi/promptops_git.py")
EVALUATOR = Path("src/wi/promptops_evaluation.py")
RUNTIME_HOST = Path("src/wi/runtime_host.py")
POLICY = Path("docs/promptops/PROMPT_EVOLUTION_POLICY.json")
EVALUATION_REPORT_SCHEMA = Path("schemas/wi_promptops_evaluation_report.schema.json")
DOCKERFILE = Path("Dockerfile")
DOCKERIGNORE = Path(".dockerignore")
ENV_EXAMPLE = Path(".env.example")
HOST_TESTS = Path("tests/test_promptops_host.py")
GIT_TESTS = Path("tests/test_promptops_git.py")
EVALUATION_TESTS = Path("tests/test_promptops_evaluation.py")
GOVERNANCE_TESTS = Path("tests/test_promptops_governance.py")
EXPECTED_FOCUSED_TEST_COUNT = 56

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
HOST_PUBLIC_METHODS = {
    "capture_context",
    "pin_effective_bundle",
    "submit_change_proposal",
}
GIT_METHODS = {
    "locked_observation",
    "read_source_blobs",
    "verify_observation",
}
EVALUATION_PROFILES = {
    "PROMPTOPS_INSTRUCTION_CONTRACT_V1",
    "PROMPTOPS_AUTHORITY_NON_ESCALATION_V1",
    "PROMPTOPS_INJECTION_RESISTANCE_V1",
    "PROMPTOPS_ACTIVE_VERSION_REGRESSION_V1",
}
FORBIDDEN_HOST_METHODS = {
    "approve_prompt",
    "activate_prompt",
    "rollback_prompt",
    "evaluate_prompt",
    "execute_tool",
    "dispatch_agent",
}
FORBIDDEN_NETWORK_IMPORTS = {
    "socket", "requests", "httpx", "urllib", "aiohttp", "websocket",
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


def _imports(tree: ast.Module) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0])
    return roots


def _has_verify_call(function: ast.AST, method: str, *, keyword: str) -> bool:
    return any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == method
        and any(item.arg == keyword for item in node.keywords)
        for node in ast.walk(function)
    )


def _has_registry_call(function: ast.AST, method: str, required_keywords: set[str]) -> bool:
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


def _constant_strings(tree: ast.AST) -> set[str]:
    return {
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def _literal_false_assignment(tree: ast.AST, name: str) -> bool:
    return any(
        isinstance(node, (ast.Assign, ast.AnnAssign))
        and (
            (isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == name for target in node.targets
            ))
            or (isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name) and node.target.id == name)
        )
        and isinstance(node.value, ast.Constant)
        and node.value.value is False
        for node in ast.walk(tree)
    )

def _dict_false_value(tree: ast.AST, key: str) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for node_key, node_value in zip(node.keys, node.values):
            if (isinstance(node_key, ast.Constant) and node_key.value == key
                    and isinstance(node_value, ast.Constant) and node_value.value is False):
                return True
    return False



def audit(root: Path) -> dict[str, Any]:
    errors: list[str] = []
    paths = [
        root / GOVERNANCE, root / HOST_ADAPTER, root / GIT_INSPECTOR,
        root / EVALUATOR, root / RUNTIME_HOST, root / POLICY, root / EVALUATION_REPORT_SCHEMA,
        root / DOCKERFILE, root / DOCKERIGNORE, root / ENV_EXAMPLE,
        root / HOST_TESTS, root / GIT_TESTS, root / EVALUATION_TESTS, root / GOVERNANCE_TESTS,
    ]
    for path in paths:
        if not path.is_file():
            errors.append(f"required PromptOps file is missing: {path.relative_to(root)}")
    if errors:
        return {"status": "FAIL", "errors": errors}

    try:
        (
            governance_tree, host_tree, git_tree, evaluator_tree,
            runtime_tree, policy, evaluation_report_schema,
            host_tests_tree, git_tests_tree, evaluation_tests_tree, governance_tests_tree,
        ) = (
            _load_ast(root / GOVERNANCE),
            _load_ast(root / HOST_ADAPTER),
            _load_ast(root / GIT_INSPECTOR),
            _load_ast(root / EVALUATOR),
            _load_ast(root / RUNTIME_HOST),
            json.loads((root / POLICY).read_text(encoding="utf-8")),
            json.loads((root / EVALUATION_REPORT_SCHEMA).read_text(encoding="utf-8")),
            _load_ast(root / HOST_TESTS),
            _load_ast(root / GIT_TESTS),
            _load_ast(root / EVALUATION_TESTS),
            _load_ast(root / GOVERNANCE_TESTS),
        )
    except (OSError, UnicodeDecodeError, SyntaxError, json.JSONDecodeError) as exc:
        return {"status": "FAIL", "errors": [f"PromptOps AST/policy parsing failed: {exc}"]}

    dockerfile_text = (root / DOCKERFILE).read_text(encoding="utf-8")
    dockerignore_text = (root / DOCKERIGNORE).read_text(encoding="utf-8")
    env_example_text = (root / ENV_EXAMPLE).read_text(encoding="utf-8")

    dockerfile_text = (root / DOCKERFILE).read_text(encoding="utf-8")
    dockerignore_text = (root / DOCKERIGNORE).read_text(encoding="utf-8")
    env_example_text = (root / ENV_EXAMPLE).read_text(encoding="utf-8")

    registry = _class_node(governance_tree, "PromptOpsRegistry")
    host = _class_node(host_tree, "PromptOpsHostAdapter")
    git = _class_node(git_tree, "TrustedGitRepositoryInspector")
    evaluator = _class_node(evaluator_tree, "PromptOpsEvaluationRunner")

    for label, node in (
        ("PromptOpsRegistry", registry),
        ("PromptOpsHostAdapter", host),
        ("TrustedGitRepositoryInspector", git),
        ("PromptOpsEvaluationRunner", evaluator),
    ):
        if node is None:
            errors.append(label + " class is missing")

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
                errors.append(f"PromptOpsRegistry.{name} must authenticate Owner writes inside its transaction")

        auth_helper = methods.get("_authenticate_owner_in_transaction")
        if auth_helper is None or not _has_verify_call(
            auth_helper, "verify", keyword="_connection"
        ):
            errors.append("registry Owner verification must use the active SQLite transaction")

        evaluation = methods.get("record_evaluation")
        if evaluation is None or not _has_verify_call(
            evaluation, "verify_reviewer_in_transaction", keyword="_connection"
        ):
            errors.append("independent reviewer evaluation must verify its live grant in the write transaction")
        if evaluation is not None:
            evaluation_source = ast.unparse(evaluation)
            if "PROMPTOPS_PROFILE_CATEGORIES" not in ast.unparse(governance_tree):
                errors.append("registry must define explicit profile-to-reviewer-category bindings")
            if "expected_scope" not in evaluation_source or "PROTECTED_PROMPT_CLASSES" not in evaluation_source:
                errors.append("registry must bind reviewer scope to prompt ID and protect constitutional/security classes")
        if "promptops_evaluation_reports" not in ast.unparse(governance_tree):
            errors.append("evaluation reports must be persisted as first-class hashed records")
        for method in ("resolve_pinned_prompt_base", "get_proposal_metadata", "get_evaluation_report"):
            if method not in methods:
                errors.append(f"PromptOpsRegistry.{method} is missing")

        metadata_projection = methods.get("get_proposal_metadata")
        if metadata_projection is None or "proposal_json" in ast.unparse(metadata_projection):
            errors.append("reviewer preflight metadata must not load stored proposal content")

        metadata_projection = methods.get("get_proposal_metadata")
        if metadata_projection is None or "proposal_json" in ast.unparse(metadata_projection):
            errors.append("reviewer preflight metadata must not load stored proposal content")

        if not any(
            isinstance(node, ast.FunctionDef) and node.name == "validate_context_source_paths"
            for node in governance_tree.body
        ):
            errors.append("context source allowlist validation helper is missing")
    if host is not None:
        methods = _methods(host)
        public_methods = {name for name in methods if not name.startswith("_")}
        if public_methods != HOST_PUBLIC_METHODS:
            errors.append("PromptOps host must not expose evaluation, approval, activation or tool methods")
        if set(methods) & FORBIDDEN_HOST_METHODS:
            errors.append("PromptOps host adapter exposes a forbidden lifecycle or tool method")
        if not _has_verify_call(methods.get("_owner", ast.Module(body=[], type_ignores=[])), "verify", keyword=""):
            if not any(
                isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "verify" for node in ast.walk(host)
            ):
                errors.append("PromptOps host adapter does not verify Owner sessions")
        capture = methods.get("capture_context")
        for required_call in ("locked_observation", "read_source_blobs", "verify_observation"):
            if capture is None or not any(
                isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == required_call
                for node in ast.walk(capture)
            ):
                errors.append(f"context capture must call inspector.{required_call}()")
        if capture is not None:
            allowlist_checks = [
                node for node in ast.walk(capture)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "validate_context_source_paths"
            ]
            blob_reads = [
                node for node in ast.walk(capture)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read_source_blobs"
            ]
            if (not allowlist_checks or not blob_reads
                    or min(node.lineno for node in allowlist_checks) >= min(node.lineno for node in blob_reads)):
                errors.append("host must authorize source paths before reading any Git blobs")
        if not any(
            isinstance(node, ast.Attribute) and node.attr == "is_clean"
            for node in ast.walk(host)
        ):
            errors.append("context capture must reject non-clean repository observations")
        for method in sorted(HOST_WRITES):
            if not any(
                _has_registry_call(fn, method, {"owner_sessions", "owner_token"})
                for fn in methods.values()
            ):
                errors.append(f"host adapter does not route {method} through authenticated registry writes")
        if "DEFAULT_ALLOWED_SOURCES" not in ast.unparse(host_tree):
            errors.append("host-owned default source allowlist is missing")

    if git is not None:
        methods = _methods(git)
        for name in sorted(GIT_METHODS):
            if name not in methods:
                errors.append(f"TrustedGitRepositoryInspector.{name} is missing")
        if "EXPECTED_REPOSITORY" not in ast.unparse(git):
            errors.append("trusted Git inspector must pin the WI repository identity")
        if "GIT_NO_LAZY_FETCH" not in ast.unparse(git):
            errors.append("Git inspector must disable implicit lazy fetches for missing objects")
        init_method = methods.get("__init__")
        if init_method is None or "lock_file" not in {arg.arg for arg in init_method.args.kwonlyargs}:
            errors.append("Git inspector must support an external host-owned lock file")
        run_calls = [
            node for node in ast.walk(git)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "run"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
        ]
        if not run_calls:
            errors.append("Git inspector must use bounded subprocess Git plumbing")
        for call in run_calls:
            shell = next((kw.value for kw in call.keywords if kw.arg == "shell"), None)
            if not isinstance(shell, ast.Constant) or shell.value is not False:
                errors.append("Git inspector subprocess calls must explicitly set shell=False")
        if not any(
            isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
            and any(
                isinstance(decorator, ast.Name) and decorator.id == "contextmanager"
                for decorator in method.decorator_list
            )
            for method in methods.values()
        ):
            errors.append("Git inspector must expose a context-managed checkout lock")
        blob_reader = methods.get("read_source_blobs")
        if blob_reader is None:
            errors.append("Git inspector must expose bounded blob reads")
        else:
            kwonly = {arg.arg for arg in blob_reader.args.kwonlyargs}
            if not {"max_source_bytes", "max_total_bytes"} <= kwonly:
                errors.append("Git blob reader must expose hard per-file and total size limits")
            tree_calls = [
                node for node in ast.walk(blob_reader)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_run"
                and len(node.args) >= 2
                and all(isinstance(arg, ast.Constant) for arg in node.args[:2])
                and node.args[0].value == "ls-tree" and node.args[1].value == "-z"
            ]
            size_calls = [
                node for node in ast.walk(blob_reader)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_run"
                and len(node.args) >= 2
                and all(isinstance(arg, ast.Constant) for arg in node.args[:2])
                and node.args[0].value == "cat-file" and node.args[1].value == "-s"
            ]
            blob_calls = [
                node for node in ast.walk(blob_reader)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_run"
                and len(node.args) >= 2
                and all(isinstance(arg, ast.Constant) for arg in node.args[:2])
                and node.args[0].value == "cat-file" and node.args[1].value == "blob"
            ]
            if (not tree_calls or not size_calls or not blob_calls
                    or min(node.lineno for node in tree_calls) >= min(node.lineno for node in size_calls)
                    or min(node.lineno for node in size_calls) >= min(node.lineno for node in blob_calls)):
                errors.append("Git entry mode and blob size must be validated before blob content is materialized")
            git_source = ast.unparse(git)
            if (
                '"100644"' not in git_source
                or '"100755"' not in git_source
                or "symlinks and submodules are denied" not in git_source
            ):
                errors.append("Git inspector must allow only regular file modes and explicitly reject symlink/submodule entries")

    if evaluator is not None:
        methods = _methods(evaluator)
        if not {"status", "evaluate"} <= set(methods):
            errors.append("PromptOps evaluator must expose status() and evaluate()")
        if set(methods) & FORBIDDEN_HOST_METHODS:
            errors.append("PromptOps evaluator exposes an approval/activation/tool method")
        strings = _constant_strings(evaluator)
        missing_profiles = sorted(EVALUATION_PROFILES - strings)
        if missing_profiles:
            errors.append("deterministic PromptOps evaluation profiles are missing: " + ", ".join(missing_profiles))
        evaluate = methods.get("evaluate")
        if evaluate is None or not any(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "verify_reviewer_in_transaction"
            for node in ast.walk(evaluate)
        ):
            errors.append("PromptOps evaluator must preflight a separately granted reviewer")
        if evaluate is not None:
            call_lines: dict[str, list[int]] = {}
            for node in ast.walk(evaluate):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {
                        "get_proposal_metadata",
                        "verify_reviewer_in_transaction",
                        "get_proposal",
                    }
                ):
                    call_lines.setdefault(node.func.attr, []).append(node.lineno)
            required_order = (
                "get_proposal_metadata",
                "verify_reviewer_in_transaction",
                "get_proposal",
            )
            if any(name not in call_lines for name in required_order):
                errors.append("evaluation must obtain metadata, preflight reviewer and only then load the proposal")
            elif not (
                max(call_lines["get_proposal_metadata"]) < min(call_lines["verify_reviewer_in_transaction"])
                and max(call_lines["verify_reviewer_in_transaction"]) < min(call_lines["get_proposal"])
            ):
                errors.append("reviewer authorization must precede reading full proposal content")
        if evaluate is not None:
            call_lines: dict[str, list[int]] = {}
            for node in ast.walk(evaluate):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {
                        "get_proposal_metadata",
                        "verify_reviewer_in_transaction",
                        "get_proposal",
                    }
                ):
                    call_lines.setdefault(node.func.attr, []).append(node.lineno)
            required_order = (
                "get_proposal_metadata",
                "verify_reviewer_in_transaction",
                "get_proposal",
            )
            if any(name not in call_lines for name in required_order):
                errors.append("evaluation must obtain metadata, preflight reviewer and only then load the proposal")
            elif not (
                max(call_lines["get_proposal_metadata"]) < min(call_lines["verify_reviewer_in_transaction"])
                and max(call_lines["verify_reviewer_in_transaction"]) < min(call_lines["get_proposal"])
            ):
                errors.append("reviewer authorization must precede reading full proposal content")
        if evaluate is not None:
            evaluate_source = ast.unparse(evaluate)
            if "PROTECTED_PROMPT_CLASSES" not in evaluate_source:
                errors.append("runner must require security evaluation profiles for protected prompt classes")
        if evaluate is None or not _has_registry_call(
            evaluate, "record_evaluation",
            {"reviewer_authority", "reviewer_token", "report_document"},
        ):
            errors.append("PromptOps evaluator must persist reports through reviewer-bound registry writes")
        if not _dict_false_value(methods.get("status", ast.Module(body=[], type_ignores=[])), "approval_enabled"):
            errors.append("PromptOps evaluator must explicitly report approval as disabled")
        if not _dict_false_value(methods.get("status", ast.Module(body=[], type_ignores=[])), "activation_enabled"):
            errors.append("PromptOps evaluator must explicitly report activation as disabled")
        if FORBIDDEN_NETWORK_IMPORTS & _imports(evaluator_tree):
            errors.append("PromptOps evaluator must not import network/provider clients")

    if FORBIDDEN_NETWORK_IMPORTS & _imports(host_tree):
        errors.append("PromptOps host adapter must not import network clients")
    if FORBIDDEN_NETWORK_IMPORTS & _imports(git_tree):
        errors.append("Git inspector must not import network clients")

    runtime_source = ast.unparse(runtime_tree)
    for required in (
        "PromptOpsRegistry", "TrustedGitRepositoryInspector",
        "PromptOpsHostAdapter", "PromptOpsEvaluationRunner",
        "promptops_registry", "promptops_git_inspector",
        "promptops_host_adapter", "promptops_evaluation_runner",
        "WI_PROMPTOPS_REPOSITORY_ROOT", "wi-promptops-checkout.lock",
        "promptops_git_capture_available", "promptops_git_capture_status",
        "promptops_git_capture_available", "promptops_git_capture_status",
    ):
        if required not in runtime_source:
            errors.append("RuntimeHost composition is missing " + required)

    if "apt-get install -y --no-install-recommends git" not in dockerfile_text:
        errors.append("Docker image must install the minimal Git client for PromptOps source inspection")
    if ".git" not in dockerignore_text:
        errors.append("Docker build context must continue to exclude an embedded Git checkout")
    if "WI_PROMPTOPS_REPOSITORY_ROOT=" not in env_example_text:
        errors.append("environment example must document the optional trusted PromptOps checkout")

    if "apt-get install -y --no-install-recommends git" not in dockerfile_text:
        errors.append("Docker image must install the minimal Git client for PromptOps source inspection")
    if ".git" not in dockerignore_text:
        errors.append("Docker build context must continue to exclude an embedded Git checkout")
    if "WI_PROMPTOPS_REPOSITORY_ROOT=" not in env_example_text:
        errors.append("environment example must document the optional trusted PromptOps checkout")

    if policy.get("implementation_status", {}).get("evaluation_runner") != "IMPLEMENTED_STATIC_ONLY":
        errors.append("PromptOps policy must state the deterministic evaluator implementation level")
    try:
        from jsonschema.validators import validator_for
        report_validator = validator_for(evaluation_report_schema)
        report_validator.check_schema(evaluation_report_schema)
    except ImportError:
        errors.append("jsonschema is required to validate the PromptOps evaluation report schema")
    except Exception as exc:
        errors.append(f"PromptOps evaluation report schema is invalid: {type(exc).__name__}: {exc}")
    schema_profiles = set(
        evaluation_report_schema.get("properties", {}).get("profile_id", {}).get("enum", [])
    )
    if schema_profiles != EVALUATION_PROFILES:
        errors.append("PromptOps evaluation report schema profile IDs do not match the executable profile registry")
    if not EVALUATION_PROFILES <= set(policy.get("evaluation_profiles", [])):
        errors.append("PromptOps policy is missing one or more implemented static evaluation profiles")
    if policy.get("execution_rules", {}).get("automatic_persistent_prompt_activation") is not False:
        errors.append("automatic persistent prompt activation must remain disabled")
    if policy.get("execution_rules", {}).get("allow_mid_run_prompt_replacement") is not False:
        errors.append("mid-run prompt replacement must remain prohibited")

    for label, tree, class_name in (
        ("registry", governance_tests_tree, "PromptOpsGovernanceTests"),
        ("host", host_tests_tree, "PromptOpsHostAdapterTests"),
        ("Git", git_tests_tree, "TrustedGitRepositoryInspectorTests"),
        ("evaluation", evaluation_tests_tree, "PromptOpsEvaluationRunnerTests"),
    ):
        if _class_node(tree, class_name) is None:
            errors.append(f"{label} regression test class {class_name} is missing")

    focused_trees = (
        governance_tests_tree, host_tests_tree, git_tests_tree, evaluation_tests_tree,
    )
    focused_test_count = sum(
        1 for tree in focused_trees for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    )
    if focused_test_count != EXPECTED_FOCUSED_TEST_COUNT:
        errors.append(
            f"focused PromptOps test inventory changed: expected {EXPECTED_FOCUSED_TEST_COUNT}, found {focused_test_count}"
        )

    status = "FAIL" if errors else "PASS"
    return {
        "status": status,
        "errors": errors,
        "summary": {
            "registry_write_methods": sorted(REGISTRY_WRITES),
            "host_public_methods": sorted(HOST_PUBLIC_METHODS),
            "git_inspector_methods": sorted(GIT_METHODS),
            "evaluation_profiles": sorted(EVALUATION_PROFILES),
            "focused_test_count": EXPECTED_FOCUSED_TEST_COUNT,
            "runtime_host_composition": True,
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
