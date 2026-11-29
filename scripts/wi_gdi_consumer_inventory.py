#!/usr/bin/env python3
"""Build a conservative AST inventory of GDI trust-boundary consumers.

This is static discovery tooling, not proof of runtime reachability or authorization.
It deliberately reports candidate method calls instead of claiming complete data-flow
resolution. Review every result and supplement it with dynamic/runtime evidence.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

TARGET_MODULES = {
    "knowledge": ("KnowledgeStore",),
    "research_intelligence": ("ResearchIntelligence",),
    "institutional": ("InstitutionalGraph", "InstitutionalGraphOwnerAccess", "DecisionJournal"),
}

TARGETS = {
    "KnowledgeStore": {
        "module": "knowledge",
        "methods": {
            "register_source", "enable_source", "disable_source", "get_source",
            "list_sources", "ingest_document", "get_reviewed_document_bytes",
            "get_reviewed_document_bytes_authenticated",
            "list_documents", "review_document", "create_claim", "attach_evidence",
            "assess_claim", "get_claim", "get_source_perspective",
            "record_source_perspective", "list_claims", "summary",
            "summary_authenticated", "list_sources_authenticated",
            "list_documents_authenticated", "list_claims_authenticated",
        },
    },
    "ResearchIntelligence": {
        "module": "research_intelligence",
        "methods": {
            "register_source", "register_source_authenticated", "create_claim", "create_claim_authenticated",
            "add_evidence", "add_evidence_authenticated", "review_evidence",
            "review_evidence_authenticated", "assess_claim", "promote_claim",
            "promote_claim_authenticated", "get_source", "get_claim",
            "summary", "summary_authenticated",
        },
    },
    "InstitutionalGraph": {
        "module": "institutional",
        "methods": {"add_node", "add_edge", "neighbors"},
    },
    "InstitutionalGraphOwnerAccess": {
        "module": "institutional",
        "methods": {"add_node", "add_edge", "neighbors"},
    },
    "DecisionJournal": {
        "module": "institutional",
        "methods": {
            "create", "create_authenticated", "create_from_envelope",
            "create_from_envelope_authenticated", "add_forecast",
            "add_forecast_authenticated", "resolve", "get", "get_authenticated",
            "brier_scores", "brier_scores_authenticated",
        },
    },
}


def _module_name(path: Path, root: Path) -> str:
    relative = path.relative_to(root).with_suffix("")
    return ".".join(relative.parts)


class InventoryVisitor(ast.NodeVisitor):
    def __init__(self, path: Path, root: Path):
        self.path = path.relative_to(root).as_posix()
        self.import_aliases: dict[str, str] = {}
        self.module_aliases: dict[str, str] = {}
        self.receiver_classes: dict[str, str] = {}
        self.constructor_calls: list[dict[str, Any]] = []
        self.method_candidates: list[dict[str, Any]] = []
        self.class_definitions: list[dict[str, Any]] = []
        self._scope: list[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            module_path = alias.name
            module_name = module_path.rsplit(".", 1)[-1]
            if module_name in TARGET_MODULES and alias.asname:
                self.module_aliases[alias.asname] = module_name
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        for alias in node.names:
            for class_name, spec in TARGETS.items():
                if module.endswith("." + spec["module"]) and alias.name == class_name:
                    self.import_aliases[alias.asname or alias.name] = class_name
            if alias.name in TARGET_MODULES and (module == "wi" or module.endswith(".wi")):
                self.module_aliases[alias.asname or alias.name] = alias.name
        self.generic_visit(node)

    def _constructor_class(self, node: ast.AST) -> str | None:
        if not isinstance(node, ast.Call):
            return None
        func = node.func
        if isinstance(func, ast.Name):
            return self.import_aliases.get(func.id)
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            module_name = self.module_aliases.get(func.value.id)
            if module_name and func.attr in TARGET_MODULES[module_name]:
                return func.attr
        return None

    def _receiver_key(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            if node.id == "self" and self._scope:
                class_scope = self._scope[0]
                return f"class:{class_scope}:self"
            return "scope:" + ".".join(self._scope) + ":" + node.id
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self" and self._scope:
            return f"class:{self._scope[0]}:self.{node.attr}"
        return "scope:" + ".".join(self._scope) + ":" + ast.unparse(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        resolved = self._constructor_class(node.value)
        if resolved is None and isinstance(node.value, (ast.Name, ast.Attribute)):
            resolved = self.receiver_classes.get(self._receiver_key(node.value))
        for target in node.targets:
            if isinstance(target, (ast.Name, ast.Attribute)):
                key = self._receiver_key(target)
                if resolved:
                    self.receiver_classes[key] = resolved
                else:
                    self.receiver_classes.pop(key, None)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        resolved = self._constructor_class(node.value) if node.value is not None else None
        if resolved is None and isinstance(node.value, (ast.Name, ast.Attribute)):
            resolved = self.receiver_classes.get(self._receiver_key(node.value))
        if isinstance(node.target, (ast.Name, ast.Attribute)):
            key = self._receiver_key(node.target)
            if resolved:
                self.receiver_classes[key] = resolved
            else:
                self.receiver_classes.pop(key, None)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scope.append(node.name)
        if node.name in TARGETS:
            self.class_definitions.append({
                "class": node.name, "file": self.path, "line": node.lineno,
            })
        self.generic_visit(node)
        self._scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Name):
            target = self.import_aliases.get(func.id)
            if target:
                self.constructor_calls.append({
                    "class": target, "file": self.path, "line": node.lineno,
                    "scope": ".".join(self._scope), "expression": ast.unparse(node)[:240],
                })
        elif isinstance(func, ast.Attribute):
            receiver = func.value
            if isinstance(receiver, ast.Name):
                module_name = self.module_aliases.get(receiver.id)
                if module_name and func.attr in TARGET_MODULES[module_name]:
                    self.constructor_calls.append({
                        "class": func.attr, "file": self.path, "line": node.lineno,
                        "scope": ".".join(self._scope),
                        "expression": ast.unparse(node)[:240],
                        "import_style": "module_alias",
                    })
            method = func.attr
            receiver_class = self.receiver_classes.get(self._receiver_key(receiver))
            matching_classes = [receiver_class] if receiver_class in TARGETS else [
                name for name, spec in TARGETS.items() if method in spec["methods"]
            ]
            for class_name in matching_classes:
                if method in TARGETS[class_name]["methods"]:
                    self.method_candidates.append({
                        "candidate_class": class_name, "method": method,
                        "file": self.path, "line": node.lineno,
                        "scope": ".".join(self._scope),
                        "receiver": ast.unparse(receiver)[:160],
                        "receiver_resolution": "constructor_assignment" if receiver_class else "method_name_only",
                        "expression": ast.unparse(node)[:240],
                    })
        self.generic_visit(node)


def build_inventory(root: Path) -> dict[str, Any]:
    root = root.resolve()
    source_roots = [root / "src", root / "tests", root / "scripts"]
    files: list[Path] = []
    files_by_root: dict[str, int] = {}
    for source_root in source_roots:
        discovered = sorted(source_root.rglob("*.py")) if source_root.exists() else []
        files_by_root[source_root.name] = len(discovered)
        files.extend(discovered)
    parse_errors: list[dict[str, str]] = []
    constructors: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    definitions: list[dict[str, Any]] = []
    parsed = 0

    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as exc:
            parse_errors.append({"file": path.relative_to(root).as_posix(),
                                 "error": f"{type(exc).__name__}: {exc}"})
            continue
        parsed += 1
        visitor = InventoryVisitor(path, root)
        visitor.visit(tree)
        constructors.extend(visitor.constructor_calls)
        calls.extend(visitor.method_candidates)
        definitions.extend(visitor.class_definitions)

    return {
        "schema_version": 1,
        "scope": "src/, tests/ and scripts/ Python AST; static candidate inventory only",
        "files_discovered": len(files),
        "files_by_root": files_by_root,
        "files_parsed": parsed,
        "parse_errors": parse_errors,
        "class_definitions": definitions,
        "constructor_calls": constructors,
        "method_call_candidates": calls,
        "limitations": [
            "No runtime reachability or authorization proof.",
            "Only simple assignments from recognized constructors (or aliases of those variables) resolve a receiver class; branch-sensitive reassignment and interprocedural returns are not modeled.",
            "Unresolved method-name matches are retained as broad candidates and can include unrelated objects; manually triage them.",
            "Dynamic imports, reflection, aliases through attributes, dependency injection, "
            "decorators and runtime receiver types are not fully resolved.",
            "Module-alias constructor resolution is limited to explicit aliases such as "
            "'import wi.knowledge as knowledge_module'; unaliased dotted imports are not resolved.",
            "A missing result does not prove a method has no callers.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="Optional JSON output path; stdout otherwise.")
    args = parser.parse_args()
    report = build_inventory(args.root)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
