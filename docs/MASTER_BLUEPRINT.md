# WI Master Blueprint
Version 0.1.0 · Foundational baseline · Design only

## Mission
Build a modular local-first multi-agent operating system to improve Whetzy first, then expand into creative production, marketing, distribution, business intelligence and a separately governed Financial Intelligence division. Design for future capability but start with existing hardware, local models, free tools and verified free tiers.

## Modules
WI Director; Orchestrator; Agent Runtime; Independent Auditor; Evolution Engine; Agent Society; Mission Control; Memory/Knowledge; Policy/Approval Engine; Connector Gateway; Resource/Cost Guard; Whetzy and Financial Intelligence divisions.

## Objectives
Convert owner goals into explicit missions; decompose into dependent tasks with acceptance criteria; coordinate specialists with bounded inference concurrency; persist state; link reports to evidence; surface uncertainty and stale data; evaluate by evidence; enable supervised cross-training; support leadership contests and succession; isolate divisions; remain useful offline.

## Non-goals
WI is not AGI, financial adviser or profit guarantee. No initial real trading. No spending, subscriptions, billing changes, publication, bulk outreach, production mutation, DNS changes or customer-record changes without exact approval. No Whetzy modifications merely because GitHub access exists. Multiple personas on one model are not independent corroboration.

## Architecture layers
Experience; API; orchestration; agent runtime; governance; model gateway; connector gateway; knowledge; evidence; observability.

## Initial technology
Python 3.12, SQLite/FTS5, Pydantic, pytest, Ruff, existing Ollama, OpenCode and lightweight local UI after compatibility review. Start modular monolith; add heavy infrastructure only for measured need and ADR.

## Hardware constraints
Previously reported Ryzen 5 7530U, 6 cores/12 threads, approximately 13.84 GB RAM; earlier free RAM 3.04 GB. Owner later reported approximately 18 GB free disk; recheck before installs. Disk is not RAM. Start one active local LLM inference unless measurement proves more safe. Bounded queue, deterministic parallel tasks, context/output caps, no automatic model downloads.

## Authority
Human owner → WI Director → division councils → chiefs → department leads → specialists → tools. Policy/security/owner boundaries are not subject to agent votes. No agent elevates its own permissions or edits risk caps.

## Divisions
Whetzy (Looney Tunes internal callsigns): product, engineering, learning science, content, support, growth, marketing, creative and revenue intelligence.
Financial Intelligence (Dragon Ball internal callsigns): public-market research, data validation, quant, backtesting, paper trading, portfolio simulation and risk.
Separate credentials, data scopes, connectors and logs.

## Agent lifecycle
Stable ID/version, callsign, division, role, mandate, specialties, skills, tool allowlist, data scope, model profile, resource budget, evaluations, audit/promotion history and retirement path. Proposed → sandboxed → evaluated → shadow → probationary → active → suspended/deprecated.

## Mission lifecycle
Objective, scope/exclusions, owner, division, tasks/dependencies, acceptance, risk, reversibility, tool permissions, resource/cost cap, approvals, evidence, rollback. States: draft, planned, queued, running, waiting-approval, blocked, failed, cancelled, completed-pending-audit, accepted, rejected, rolled-back.

## Evidence
Label claims verified fact, measured result, inference, hypothesis, recommendation or unknown. Link to evidence/time. Failed connector means visibility gap, not healthy status.

## Evolution
Proposals for agents/roles/skills require recurring capability gap, reason existing agents cannot cover it, measurable benefit, resource/cost/security impact, evaluation plan and retirement criteria. Proposer cannot evaluate/approve itself. Permanent roles and privileged changes require Council recommendation and owner approval. Initially agents are logical manifests sharing bounded runtime.

## Acceptance
Tested contracts; denied unauthorized actions; exact-payload approvals; independent kill switch; reproducible audits; real UI events; isolated divisions; no secrets in source/logs; paid fallback blocked; safe pause under resource pressure; docs match implementation.