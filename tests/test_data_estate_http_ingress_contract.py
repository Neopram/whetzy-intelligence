"""Deferred static regressions for AXIOM-145 HTTP writer ingress discovery.

These tests inspect source/configuration only. They are intentionally NOT_RUN
until the Owner authorizes the final behavioral suite.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MISSION_CONTROL = ROOT / "src" / "wi" / "mission_control.py"
RUNTIME_HOST = ROOT / "src" / "wi" / "runtime_host.py"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _handler_methods(source: str) -> set[str]:
    tree = ast.parse(source)
    handler = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Handler"
    )
    return {
        node.name for node in handler.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("do_")
    }


def test_http_handler_methods_are_explicitly_inventoried() -> None:
    methods = _handler_methods(MISSION_CONTROL.read_text(encoding="utf-8"))
    assert methods == {"do_GET", "do_POST"}


def test_post_ingress_checks_host_and_origin_before_route_dispatch() -> None:
    source = MISSION_CONTROL.read_text(encoding="utf-8")
    tree = ast.parse(source)
    handler = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Handler")
    post = next(node for node in handler.body if isinstance(node, ast.FunctionDef) and node.name == "do_POST")
    calls = [
        node.func.attr for node in ast.walk(post)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    ]
    assert "_host_allowed" in calls
    assert "_origin_allowed" in calls


def test_threaded_http_server_uses_daemon_request_threads() -> None:
    source = MISSION_CONTROL.read_text(encoding="utf-8")
    assert "ThreadingHTTPServer" in source
    assert "httpd.daemon_threads=True" in source


def test_runtime_tick_drain_is_not_misclassified_as_http_request_drain() -> None:
    host = RUNTIME_HOST.read_text(encoding="utf-8")
    mission_control = MISSION_CONTROL.read_text(encoding="utf-8")
    assert "active_ticks" in host
    assert "active_requests" not in host
    assert "active_requests" not in mission_control


def test_writer_registry_remains_incomplete_until_http_ingress_is_attested() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    participants = registry["process_and_service_participants"]
    assert any(item["participant_id"] == "mission-control-http-server" for item in participants)



def test_route_guard_inventory_is_bound_to_exact_mission_control_source() -> None:
    inventory = json.loads(
        (ROOT / "config" / "wi_http_route_guard_inventory_2026-12-14.json").read_text(
            encoding="utf-8"
        )
    )
    assert inventory["source_blob_sha"] == "f579b396b27444e39fbbefb5c2d0d1740eeb2003"
    assert inventory["summary"]["route_guard_condition_count"] == 324
    assert inventory["summary"]["by_method"] == {"GET": 135, "POST": 189}
    assert inventory["summary"]["unique_literal_method_path_pairs"] == 326
    assert inventory["summary"]["records_without_path_literal"] == 39
    assert len(inventory["records"]) == 326



def test_route_to_service_candidate_map_is_bound_to_exact_source() -> None:
    mapping = json.loads(
        (ROOT / "config" / "wi_http_route_to_service_candidates_2026-12-14.json").read_text(
            encoding="utf-8"
        )
    )
    assert mapping["source_blob_sha"] == "f579b396b27444e39fbbefb5c2d0d1740eeb2003"
    assert mapping["summary"]["route_guard_conditions"] == 324
    assert mapping["summary"]["by_method"] == {"GET": 135, "POST": 189}
    assert mapping["summary"]["unique_literal_method_path_pairs"] == 326
    assert mapping["summary"]["guards_without_path_literals"] == 39
    assert len(mapping["records"]) == 324
