# WI Virtual Infrastructure Layer — architecture and safe implementation contract

**Date:** 2026-11-29  
**Status:** design/contract only; no VM, container cluster, cloud host or infrastructure API is provisioned.  
**Parent:** WI 3.0 Master Activation and Evolution Programme.

## 1. Purpose

Introduce a provider-neutral infrastructure layer that can host isolated WI workloads without replacing RuntimeHost, TaskScheduler, AgentRuntime, WorkerSupervisor or governance. The infrastructure layer places and supervises execution environments; it does not decide what an agent may do. Authorization remains in WI's existing Owner/session/policy/capability system.

Virtual Headquarters is a human-facing spatial projection. It is not a hypervisor, VM manager or proof that a worker is deployed.

## 2. Current source reality

The repository includes RuntimeHost lifecycle, RuntimeServiceRunner, WorkerSupervisor, worker heartbeats, RuntimeOperationsSupervisor, RuntimeWatchdog, cancellation contracts and systemd/Windows service status adapters. These are service/process orchestration primitives.

The inspected source tree does not yet expose a complete canonical manager for:
- VM image catalog and signed image lifecycle;
- VM create/start/stop/delete;
- guest identity/bootstrap and attestation;
- placement across multiple hosts;
- VM-level network and disk isolation;
- snapshots and portable restore;
- host inventory, resource reservations and scheduler integration;
- per-compartment host quarantine and credential revocation.

Do not infer VM capability from service-manager adapters or the 2D/3D Virtual Headquarters renderer.

## 3. Layer boundaries

### WI control plane (existing)
- constitutional Owner / sessions / PolicyEngine;
- mission/task scheduling and exact assignments;
- principal and runtime generation;
- budgets, approvals and kill switches;
- audit and evidence ledger.

### Infrastructure manager (new, future)
- host inventory and lifecycle;
- workload placement proposal;
- image provenance and drift;
- CPU/RAM/disk/network/accelerator reservations;
- secret binding through a host-side secret manager;
- host health, drain, quarantine and recovery;
- provider adapter and resource receipt.

### Execution guest
- one bounded workload identity;
- least-privilege filesystem view;
- explicit artifact/context transfer;
- deny-by-default network;
- CPU/RAM/disk/process/time/token quotas;
- short-lived credentials and no ambient Owner secrets.

The infrastructure manager receives already-authorized workload intent. It cannot grant an AgentPrincipal, mint a session, modify policy or widen the data classification.

## 4. Canonical contract

Use typed, versioned records. Initial contracts should be pure Python data structures/protocols and JSON schemas before any hypervisor SDK is introduced.

| Record | Minimum fields |
|---|---|
| HostDescriptor | host_id, adapter_id/version, OS/arch, trust state, resource totals/free, compartments, capabilities, observed_at, expires_at |
| WorkloadSpec | workload_id, mission/task IDs, principal ID, runtime generation, image digest, required compartment/data class, tools, egress policy |
| ResourceEnvelope | cpu_millicores, memory_bytes, disk_bytes, network_bytes, accelerator class/count, wall-clock seconds, concurrency, EUR ceiling |
| PlacementProposal | host/workload IDs, policy snapshot, eligibility reasons, rejected hosts/reasons, resource reservation, expires_at, digest |
| SecretBinding | secret reference, target identity, purpose, scope, expiry; never secret material |
| WorkloadReceipt | exact image, host, start/stop timestamps, exit status, resource usage, artifact refs/hashes, ledger correlation |
| SnapshotRecord | immutable image/state digests, consistency mode, source host, storage class, retention, recovery test reference |
| HostHealth | heartbeat sequence, freshness, trust state, resource pressure, last failure, quarantine state |

Every placement proposal is non-authorizing and binds the mission/task digest, principal and runtime generation. Dispatch/placement must revalidate exact policy before start.

## 5. Adapter strategy

### First implementation
A deterministic FakeInfrastructureAdapter should support tests only. It simulates success/failure states with synthetic resource inventory and cannot access a host or network.

### Local adapter candidates
- Hyper-V: optional Windows host adapter; validate edition, feature availability, administrative requirements and backup/recovery behavior on the actual machine first.
- libvirt/Proxmox: optional Linux/KVM or remote Proxmox adapter; require a separately provisioned host and scoped API identity.
- Containers: a separate adapter and trust model; not a VM substitute where kernel isolation is required.

### Cloud adapters
Only add a provider after exact cost, retention, location, access, API scope and termination semantics are reviewed. No silent project/VM creation and no free-trial or credit overage.

Never make a specific provider mandatory for the core. A local host must remain usable without internet and without a cloud control plane.

## 6. Isolation and security requirements

- Compartment-to-host allowlist and explicit placement policy.
- No writable host path shared across trust domains.
- No shared container socket, host admin token, Owner bootstrap credential, signing key, wallet seed or model API key inside an agent guest.
- Egress denied by default; DNS pinning, redirect validation and byte/time limits on allowlisted fetch.
- Explicit inbound service ports; no public Mission Control exposure.
- Guest identities are workload-specific and revocable. Host identity is independent from agent identity.
- Secrets are injected by a host-side manager as short-lived bindings; values never enter task payloads, logs, artifacts or Git.
- Signed/pinned images, SBOM, dependency provenance, vulnerability scan and configuration drift.
- CPU/RAM/disk/IO/network/process/time budgets enforced outside the guest where possible.
- A compromised guest can be quarantined and have its identity, network and artifact grants revoked without deleting forensic evidence.

## 7. Scheduling and lifecycle

1. Mission/task is approved by existing WI flow.
2. Placement engine produces a bounded, digest-bound proposal.
3. Owner/policy authorization checks exact scope and cost.
4. Host adapter reserves resources and launches the exact image digest.
5. Guest obtains a short-lived task credential scoped to one task.
6. Runtime emits heartbeat and WorkloadReceipt events.
7. Output is written to ArtifactVault with hash and compartment ACL.
8. Reviewer inspects output; approval is not inferred from successful exit code.
9. Workload is drained/stopped; reservations are settled; ephemeral data is expired.
10. Host health and backup/restore receipts are reviewed.

Unknown health, lost heartbeat, resource overrun, policy drift, secret uncertainty or provider timeout results in HOLD/QUARANTINE, not optimistic continuation.

## 8. Recovery and failure states

Model the states explicitly: PROPOSED, RESERVED, STARTING, RUNNING, DRAINING, STOPPED, FAILED, UNKNOWN_OUTCOME, QUARANTINED, RESTORE_PENDING, RESTORED, RETIRED.

Required tests:
- launch interrupted between reservation and process start;
- host crash during execution;
- lease expiry while the host is partitioned;
- duplicate start/stop request;
- failed snapshot, corrupt image and digest mismatch;
- disk full and quota overrun;
- stale host heartbeat and clock skew;
- secret rotation while workload runs;
- restored VM with stale credentials;
- cross-compartment mount and network denial;
- host compromise and forensic quarantine.

A restore does not restore authority. Every restored host/workload must revalidate current principal, session, capability, runtime generation and task state.

## 9. Zero-budget rollout

**VI-0:** contract and threat model; no host interaction.  
**VI-1:** FakeInfrastructureAdapter and deterministic placement tests.  
**VI-2:** local sandbox spike on the Owner's host after hardware/OS capability inspection; no secrets and synthetic/public data.  
**VI-3:** independent isolation and recovery review.  
**VI-4:** optional local hypervisor adapter only with an explicitly provisioned host and FGT-approved runbook.  
**VI-5:** multi-host/remote providers only after persistent storage, backup, private networking, credentials, cost ceilings and operations ownership exist.

Free shared notebook GPUs are experiments, not schedulable production hosts. Do not turn ephemeral GPU quotas into an always-on worker pool.

## 10. Definition of done

No adapter is called implemented until it has a contract, threat model, schema compatibility test, fake adapter suite, negative isolation tests, resource-limit tests, idempotent lifecycle, recovery drills, audit receipts, cost visibility and an independent review. No adapter is active until the actual host, credential and FGT-authorized exact-scope deployment are evidenced.
