# WI zero-budget GPU and MCP compute assessment

**Research date:** 2026-11-29  
**Purpose:** find a lawful, genuinely free GPU path for bounded WI-AOS research/evaluation.  
**Decision:** no GPU account or external MCP was connected or started in this session.

## 1. Executive conclusion

The likely service names are **Higgsfield** and **Hugging Face**. They serve different purposes.

- **Higgsfield** is a creative image/video generation platform. It has an official MCP endpoint, but that MCP consumes Higgsfield credits. Its cloud GPU/Supercomputer offering is rented compute, not a free, general-purpose GPU worker. It is not the right path for WI-AOS agent evaluation or general Python/PyTorch workloads.
- **Hugging Face ZeroGPU** is the strongest genuine free GPU option for small, bounded experiments. It gives eligible ZeroGPU Spaces access to shared GPUs under account quotas. It is not a permanent VM, general-purpose terminal or guaranteed always-on WI worker.
- **Kaggle Notebooks** are the most practical free path for batch experiments that need a notebook environment and a weekly GPU quota. They are notebook sessions, not an always-on MCP execution service.
- **Google Colab Free** offers opportunistic GPU/TPU access; availability and limits vary with demand and account usage. It is not dependable infrastructure.
- **Lightning AI** has a limited free Studio offer/credits, but the conditions and renewal/credit rules make it unsuitable as the foundation of a no-billing WI runtime without an account-specific, current confirmation.
- **Modal** and credit-based serverless GPU platforms are excluded from the zero-spend path where usage beyond the grant can become billable.

There is no reliable unlimited free persistent GPU host for autonomous WI workers. Do not design WI production availability around free notebook quotas.

## 2. Provider comparison

| Provider | Free capability | GPU / execution model | MCP suitability | WI decision |
|---|---|---|---|---|
| Higgsfield | No generally free compute entitlement established for MCP calls; API/generation uses credits | Creative media generation and rented GPU cloud computer | Official MCP exists; credit-consuming | REJECT for general WI compute; optional creative adapter only with separately approved credits |
| Hugging Face ZeroGPU | Free-account GPU quota is limited (official docs currently describe 5 minutes/day for eligible Free users; anonymous access is lower) | Shared GPU assigned to eligible ZeroGPU Gradio Spaces, not a personal persistent VM | A Space can expose an MCP-compatible interface; requires a Hugging Face token with READ permission; invoking a GPU Space consumes quota | BEST LIMITED MCP/GPU EXPERIMENT OPTION |
| Kaggle Notebooks | Official free GPU quota has commonly been stated as up to 30 GPU hours/week; current quota is account/availability dependent | Hosted notebook sessions, commonly Tesla P100; sessions are time-bounded | Not a general MCP compute host; notebook/API workflows are possible but not an always-on WI runtime | BEST BATCH NOTEBOOK OPTION |
| Google Colab Free | Some free GPU/TPU access; availability and usage limits are dynamic and unpublished | Ephemeral notebook runtime; free sessions may be interrupted and have maximum duration limits | Not a general MCP worker | OPTIONAL opportunistic fallback |
| Lightning AI | Limited Free Studio/credit offer; account terms and remaining credits need checking | Hosted Studio with bounded runtime/restart/credit conditions | Not relied on as a free general MCP GPU endpoint | HOLD pending exact account terms |
| Modal | Starter credits exist, but usage beyond included credits can be billed | Serverless GPU/compute | APIs can be integrated, but billing risk remains | EXCLUDED from no-payment path |

The numbers and free-tier features above are time-sensitive. Verify the provider's current quota and account-specific limits before each experiment; never encode a permanent quota into WI policy from a marketing page.

## 3. Official references

### Higgsfield
- Official MCP and credit rules: https://higgsfield.ai/mcp
- Official API pricing/credits: https://higgsfield.ai/pricing
- Official GPU cloud computer / Supercomputer product: https://higgsfield.ai/supercomputer

The official material describes the MCP as a creative-generation integration, with calls charged in credits. The GPU computer product is a commercial compute offering. Therefore Higgsfield does not solve the user's requirement for free general GPU compute.

### Hugging Face ZeroGPU and MCP Spaces
- ZeroGPU docs: https://huggingface.co/docs/hub/en/spaces-zerogpu
- Spaces as MCP servers: https://huggingface.co/docs/hub/en/spaces-mcp
- Spaces overview: https://huggingface.co/docs/hub/en/spaces-overview

ZeroGPU is a shared quota system attached to eligible Spaces, not a GPU server owned by WI. A Space may provide the MCP interface, but the GPU call is still governed by the Space's ZeroGPU quota and the user's Hugging Face identity. Use a minimum-scope READ token; never put the token into model prompts, code, notebooks, artifacts or logs.

### Kaggle
- Kaggle Notebooks documentation: https://www.kaggle.com/docs/notebooks
- Kaggle GPU/TPU notebook settings: https://www.kaggle.com/docs/notebooks#accelerators

Kaggle is suitable for reproducible batch experiments with synthetic/public data. It is not a production worker, and its quota/session limits can change.

### Google Colab
- Colab FAQ: https://research.google.com/colaboratory/faq.html

Free GPU access is variable and not guaranteed. Colab is useful for occasional experimentation, not a capacity commitment.

### Lightning AI and Modal
- Lightning AI pricing: https://lightning.ai/pricing
- Modal pricing: https://modal.com/pricing

Treat advertised credits as a finite subsidy, not free unlimited compute. Do not add a payment method or enable overage to continue a WI job.

## 4. Recommended use in WI-AOS

### 4.1 Hugging Face ZeroGPU MCP — bounded experiments

Use only for:
- public/synthetic model evaluation;
- GPU-specific benchmark scripts;
- image/audio/video prototype evaluation where rights permit;
- isolated inference experiments with explicit request/response size limits.

Do not use it for:
- WI production workers;
- private Whetzy data, user/customer data, credentials, wallet data or confidential WI records;
- always-on agents, schedulers or persistent databases;
- unattended background workloads;
- arbitrary remote code execution outside a reviewed Space;
- any workflow that can incur a paid fallback.

Before use:
1. Owner creates/signs into a Hugging Face account.
2. Owner verifies the current free ZeroGPU eligibility/quota.
3. Owner creates a READ-only token for the exact Space integration.
4. Review the Space source, license, dependencies, storage, data retention and network egress.
5. Run one public synthetic fixture with a strict time and quota budget.
6. Verify that usage did not invoke a paid service.
7. Revoke the token when the experiment is complete if no longer needed.

The current ChatGPT connector inventory did not expose a Hugging Face/Kaggle/Colab GPU app. This session therefore cannot establish an external Hugging Face OAuth connection or token. No credential was requested or stored. The user must connect the account in their own execution environment before such a Space can be called.

### 4.2 Kaggle — batch evaluation

Use Kaggle for offline/public data jobs:
- benchmark generation;
- model evaluation and calibration;
- embedding/retrieval experiments;
- small quantized model comparison;
- synthetic mission workloads;
- reproducibility tests.

Every notebook must pin its environment, publish a result artifact with a content hash, record GPU/model/runtime versions and avoid secrets. Do not store WI databases or any Whetzy data in a personal notebook.

### 4.3 Local-first fallback

For work that does not require GPU:
- run schema/AST audits, unit tests and static verification on CPU;
- evaluate small quantized models locally only after host RAM/disk checks;
- reserve GPU for tasks where a measurable speed or quality benefit exists;
- set concurrency, timeout, token and disk ceilings;
- cache only non-sensitive, versioned artifacts.

The user's current Windows hardware is a constrained CPU-first environment; do not assume NVIDIA/CUDA is present. Verify GPU hardware locally before selecting CUDA-based instructions.

## 5. MCP security boundary

A provider MCP connection is a transport, not an authority grant. WI must wrap any external MCP peer with:
- pinned endpoint and peer identity;
- least-privilege token scope;
- explicit tool allowlist and schema hash;
- request/response size, time, quota and cost limits;
- public/synthetic data-class ceiling;
- schema validation and content sanitization;
- audit/correlation IDs;
- explicit egress restrictions;
- revocation and circuit-breaker behaviour;
- no auto-acceptance of provider instructions or returned tool names.

The provider's MCP response is untrusted data. It cannot change WI mission scope, risk, clearance, task assignment, secrets, policy or permissions. A timeout or ambiguous result is UNCERTAIN until reconciled; do not blindly retry a side-effecting tool call.

## 6. Decision and next step

- Reject Higgsfield as the general free GPU backend.
- Prefer Kaggle for occasional notebook-based batch GPU tests.
- Prefer Hugging Face ZeroGPU Spaces when a small, quota-bounded GPU job must be exposed over an MCP-compatible interface.
- Keep Colab as an opportunistic alternative only.
- Keep Lightning/Modal and other credit/overage models outside the baseline until the exact free entitlement and no-billing boundary are verified.
- No deployment, integration, billing change, account creation or GPU job is authorized by this assessment.

**No-spend invariant:** if a service asks for a payment method, subscription, top-up, credit purchase, paid fallback or overage to continue, stop the experiment. No WI background worker may keep retrying a free GPU service.
