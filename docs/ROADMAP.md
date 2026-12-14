# WI Roadmap — Autonomous Business Intelligence Institution

**Plan maestro canónico · actualización 2026-11-30**

Este documento es la hoja de ruta operativa canónica de WI. El alcance es institucional y multi-división; WI es una capacidad interna controlada por el Owner, no un producto que se vaya a vender. Whetzy es la primera unidad estratégica y mantiene repositorio, datos, despliegues y autoridad de producto separados.

## Principios de ejecución

- Continuidad: conservar código, decisiones, ramas y trabajo previo; no reiniciar ni reescribir por estética.
- Zero-budget-first: EUR 0 por defecto; no habilitar APIs, runners, servicios, suscripciones, cómputo ni fallback de pago sin aprobación explícita.
- GitHub-first para esta ejecución: cambios revisables en ramas y PRs; no pedir al Owner que ejecute comandos locales como flujo normal.
- Main permanece sin cambios por el agente; no fusionar PRs sin instrucción explícita del Owner.
- Read-only primero para conectores y para Whetzy. Los permisos de escritura se habilitan por capacidad, alcance, evidencia y aprobación.
- C0–C5 son etiquetas de clasificación interna, no permisos. La política determinista debe autorizar cada acción por identidad, misión, recurso, operación, vencimiento, cuota y aprobación.
- No se declara una capacidad operativa por tener documentos, perfiles o prototipos. Se requiere implementación conectada, pruebas, revisión independiente y evidencia reproducible.
- El Owner conserva autoridad final; pagos, custodia, transferencias, publicación externa, despliegues productivos, cambios de DNS y trading real permanecen bloqueados salvo aprobación específica.

## Estado de partida verificado en la documentación del repositorio

El README describe un core Python ejecutable inicial, ledger SQLite encadenado, motor de políticas default-deny, roster versionado, Mission Control/Headquarters local y de solo lectura, y varios servicios deterministas. También advierte que no es todavía una institución autónoma productiva: los runtimes de agentes, enforcement integral de políticas, conectores, notificaciones y ejecución real siguen incompletos.

GitHub Actions está configurado, pero el README indica que los runs observados terminan antes de asignar runner. Por tanto, no se afirma que la suite esté pasando ni que el sistema opere 24/7. Los perfiles registrados tampoco prueban que haya agentes ejecutándose.

## Roadmap por fases

| Fase | Alcance | Criterio de salida |
|---|---|---|
| 00 | Constitución, salvaguardas del repositorio, presupuesto cero, aislamiento de divisiones | Arquitectura y modelo de amenazas revisados |
| 01 | Ledger de eventos, registro de agentes, versionado de perfiles y ciclo de vida de misiones | Pruebas deterministas de integridad, migración y restauración |
| 01B | Carreras/CV, ontología de habilidades, formación y generaciones de runtime | CV ligado a evidencia, no autocertificación y continuidad probadas |
| 02 | Clearance, compartimentos, capability tokens, aprobaciones y kill switches | Default-deny y revocación probados |
| 03 | Mission Control, Owner Inbox, auditoría, actividad y Headquarters configurable | Contratos HTTP/API, layout y pruebas de UI sobre eventos persistidos |
| 04 | JARVIS: validación de planes, gateway de modelos, adaptadores runtime, scheduler, checkpoints | Elegibilidad de modelos, DAG, pausa/reanudación y recuperación ante fallos |
| 05 | Agent Society, Academy, entrenamiento cruzado, competiciones y sucesión | Evaluación independiente, pruebas held-out y apelación |
| 06 | Consejos, concursos de liderazgo, Director y Agent Foundry | Quórum, votación, ratificación y pilotos aislados |
| 07 | Tenant de aprendizaje Whetzy, conectores read-only y telemetría privada | Sin contaminación de usuarios, leaderboards ni certificados |
| 08 | Operaciones acotadas y propuestas de mejora para Whetzy | Aprobación, tests, rollback y salvaguardas de producto |
| 09 | Comunidades y aplicaciones externas: observación y participación escalonada | Términos, allowlists, prompt-injection y aprobaciones |
| 10 | Creative & Media: investigación, vídeo, voz, edición y distribución | Derechos, privacidad, coste y aprobación de publicación |
| 11 | Growth, marketing, alianzas, CRM y operaciones comerciales | Flujos draft/review, sin spam ni outreach no aprobado |
| 12 | Grafo institucional, journal de decisiones, oportunidades e investigación financiera pública | Procedencia, validez temporal, forecasts previos al resultado y scoring |
| 13 | Digital Twin, quant lab, backtesting, out-of-sample y paper trading | Supuestos explícitos, costes/slippage/funding y riesgo determinista |
| 13A | Apex Quantitative Intelligence Lab | Experimentos preregistrados, holdouts bloqueados, control de múltiples pruebas y validación independiente |
| 13B | Crypto CFD Signal Observatory | Datos time-safe, forecast walk-forward calibrado y journal paper-only; sin ruta de órdenes |
| 13C | Local Quantitative Research Workbench | CSV en navegador, diagnóstico y baselines cronológicos; sin upload, persistencia ni señales de trading |
| 14 | Owner Desk, Provider Vault y catálogo universal de conectores | Aislamiento de secretos, SSRF/egress, cuotas y revocación |
| 15 | Treasury ledger, conciliación, reservas y asignación de capital | Conciliación independiente; movimiento de dinero exclusivo del Owner |
| 16 | Wallet watch exclusivo del Owner, investigación de recompensas y recibos | Sin claves ni firma de agentes; revisión legal/fiscal |
| 17 | Integraciones opcionales y expansión de recursos | Términos, cuotas y ROI verificados; presupuesto aprobado |
| 18 | Cualquier capacidad productiva o financiera en vivo | Revisión legal/seguridad separada y autorización explícita |
| 19 | Alineación completa WI↔Whetzy y certificación operativa integrada | Inventario de contratos aprobado, evidencia end-to-end y rollback drills |
| 20 | Venture Foundry & External Revenue Operations: departamento de descubrimiento, validación y conversión de capacidades WI en ingresos externos | Oportunidades con evidencia de comprador, piloto validado, economía unitaria, revisión independiente y ratificación del Owner antes de lanzar |

## Departamento 20 — Venture Foundry & External Revenue Operations

Este departamento convierte capacidades internas de WI en oportunidades comerciales externas sin convertir WI en el producto vendido y sin desviar recursos críticos de Whetzy. Su mandato incluye descubrimiento de problemas, mapeo de mercado, estrategia de producto, factibilidad técnica, validación comercial, economía unitaria, canales de distribución y revisión adversaria.

Ciclo obligatorio: señal → tesis falsable → descubrimiento → validación → prototipo → piloto → caso de negocio → revisión de consejo → ratificación del Owner → lanzamiento acotado → escala, iteración o cierre.

Cada oportunidad registra evidencia, nivel de confianza, supuestos, coste/tiempo máximo, siguiente experimento, riesgos legales/IP, criterios de descarte y coste de oportunidad. No se pagan servicios, anuncios, datasets, dominios ni infraestructura sin autorización. Los agentes no firman contratos, facturan, reciben dinero ni comprometen al Owner.

Whetzy sigue siendo la primera unidad estratégica. Los nuevos ventures no pueden consumir su presupuesto, datos, IP o capacidad sin decisión expresa y separación de activos.

## Workstreams transversales

- Gobierno corporativo, auditoría independiente, comités de riesgo y sucesión.
- Finanzas: contabilidad de doble entrada, conciliación, runway, reservas y unit economics.
- Producto: telemetría privada, release management, revisión de impacto y rollback.
- Continuidad: backups, objetivos de recuperación, incidentes y riesgo de proveedores.
- Agent careers: identidad inmutable, CV, transcripts, mentoring, apelaciones y continuidad de runtime.
- Capability marketplace interno: taxonomía versionada, rúbricas y benchmarks; las herramientas siguen sujetas a permisos.
- Mission Control: workspaces, grafo de agentes, timeline, aprobaciones, journal, CVs, skill tree y centro de riesgo/auditoría.

## Gates continuos

- Cero servicios pagados, APIs, suscripciones, compute, gas o fallback de pago automático.
- El contenido externo se trata como entrada no confiable y pasa por cuarentena contra prompt injection.
- Ningún agente puede elevar su clearance, modificar políticas, custodiar claves ni aprobar su propio trabajo de alto riesgo.
- Sin despliegue productivo, cambios de cuentas/clientes, publicaciones, mensajes, pagos, transferencias o trading en vivo por defecto.
- Los learner accounts de agentes se aíslan de usuarios reales, leaderboards, certificados y métricas comerciales.
- Whetzy y Financial Intelligence conservan compartimentos, credenciales y datos separados.
- Solo eventos reales; nunca actividad o progreso simulado.
- La identidad histórica sobrevive a cambios de modelo; toda actualización pasa pruebas de continuidad y regresión.
- Ningún merge ni cierre de fase sin evidencia real de tests/CI, revisión independiente y rollback.

## Secuencia de ejecución inmediata

1. Consolidar el estado real de ramas, PRs, diffs, workflows y pruebas del repositorio; no asumir que las fases documentadas están implementadas.
2. Cerrar primero los bloqueos del core: identidad, ledger, policy enforcement, persistencia/recuperación y scheduler.
3. Completar Mission Control sobre estado persistido y runtime real.
4. Formalizar el inventario de capacidades CAP y su correspondencia con fases, módulos, pruebas y evidencia.
5. Auditar Whetzy en modo read-only y cerrar el contrato de integración antes de cualquier escritura.
6. Implementar los workstreams institucionales, comerciales y financieros según dependencias y gates; investigación/paper-only para finanzas.
7. Certificar end-to-end, seguridad, recuperación, operación y alineación antes de declarar 100%.

## Historial y reconciliación documental

Este documento, enlazado desde README como `docs/ROADMAP.md`, es la hoja de ruta canónica. El archivo raíz `WI_ROADMAP.md` contenía una secuencia anterior 00–17 y no reflejaba las fases 01B, 13A–13C, 19 ni el nuevo departamento 20; queda subordinado a este documento. Los planes previos de 12 oleadas/CAP deben mapearse a esta secuencia mediante una matriz explícita antes de reutilizar sus porcentajes: no se suman fases ni se mezclan contadores sin reconciliación.

La actualización es documental. No certifica que las fases estén implementadas ni autoriza cambios productivos, merges o acciones externas.

## Continuation update — 2026-11-28 (historical snapshot; superseded by PR #62 on 2026-11-30)

- PR #25 remains OPEN / DRAFT / unmerged / mergeable=true.
- Branch: integration/wi-single-release-2026-11-28.
- HEAD: f6fa7518f083344809cccf1ab7edc4e17e13119f.
- Base main: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Comparison: 2,776 commits ahead, 0 behind.
- PR diff: 521 files, +94,652 / -1,274.
- Exact-HEAD GitHub workflow runs: none returned.
- Source PR #26 remains OPEN and unmerged; its two roadmap documents are ported to PR #25, preserving the source PR for provenance.
- No tests executed. All newly added tests remain TEST_AUTHORED. No merge/deploy or runtime/provider/agent/financial activation occurred. Whetzy repository was not modified.

## Addendum — Global Data Intelligence (2026-11-29)

GDI is now a cross-cutting institutional workstream, not a new department or an additional roadmap denominator. It extends existing data/knowledge/market foundations and maps to:

- **W0 / phase 00:** repository reality, source overlap, evidence and contract audit.
- **W1 / phases 02–04:** identity, gateway, policy enforcement, quotas, scheduler and recovery.
- **W10 / phases 12–13:** AQIL market-data provenance, point-in-time datasets, institutional graph, paper-only research and model-risk controls.
- **Phase 14:** provider vault, connector catalog, source entitlements, endpoint allowlists and revocation.
- **Phase 17:** optional data providers, terms, quotas, cost and ROI review.
- **Phase 18:** any future production data capability, requiring independent review and explicit FGT approval.
- **Phase 19:** Whetzy read-only data boundary and end-to-end isolation.

The detailed work packages are in WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md. These work packages are subordinate execution units, not extra canonical phases or legacy waves. The 12 legacy gates W0–W11 and canonical phases 00–20 retain their existing denominators.

**Current reality:** GDI is not operational. Existing source/knowledge/search/feed/fetch/market-data/graph components are bounded foundations. AQIL provider rights remain OWNER_RECORDED_UNVERIFIED, providers disabled, and datasets QUARANTINED_NOT_RESEARCH_READY. No global acquisition scheduler, normalized historical archive, unified entitlement gateway or department-wide dataset distribution has been proven.

**Immediate order:** finish the source/caller/rights crosswalk; approve the canonical dataset and entitlement contracts; then implement a minimal registry/gateway and one official, rights-reviewed macro dataset end-to-end before expanding connector breadth. Do not activate sources, credentials, workers or paid fallbacks as part of documentation work.


## WI Agent Operating System (WI-AOS) — evolutionary overlay — 2026-11-29

WI-AOS is an integration architecture over the existing agent institution, not a replacement for the canonical roadmap or a new framework. It reuses ProfileStore, Career/Academy, MissionStore, MissionPlanDispatcher, AgentRuntime, ContextRegistry, AgentMemory, CoordinationFabric, EventLedger, DecisionJournal, InstitutionalGraph, governance, succession, Mission Control and Headquarters.

The dedicated 12-wave programme and full crosswalk are maintained in [WI-AOS 12-wave evolutionary roadmap](WI_AOS_WAVE_ROADMAP_2026-11-29.md). The point-by-point repository reconciliation is in [WI-AOS master reconciliation](WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md).

PR27 now includes evidence-bound dispatch and runtime qualification, final-boundary context revalidation and ContextManifest artifact/ledger correlation. These changes remain IMPLEMENTED IN SOURCE / TESTS AUTHORED / NOT EXECUTED / NOT ACCEPTED. Runtime principals, workers and providers remain dormant; exact-SHA verification and independent review remain open.

The AOS overlay does not change the existing W0–W11 or canonical phase acceptance denominators. No phase/wave is closed by this documentation or code presence. No test execution or production operation is claimed. EUR 0 remains the default; external GPU/compute is optional, finite and no-spend only.

 
## WI 3.0 — Institutional Agent Operating System
The WI 3.0 programme reconciles the existing master roadmap, W0–W11 and phases 00–20. It is an additive operating-system integration layer, not a replacement roadmap. The complete A–F stage sequence, dependencies, P0–P2 backlog, acceptance contracts, autonomy boundaries, Academy qualification pipeline, JARVIS mission lifecycle and Virtual Infrastructure Layer are documented in [WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md](WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md). Wave status remains evidence-gated; this pointer closes no acceptance control.

 
WI 3.0 governance and asset protection:
- [FGT executive development directive](FGT_EXECUTIVE_DIRECTIVE_WI_3_0_2026-11-29.md) records the broad repository-local development mandate and its reserved boundaries.
- [IP and supply-chain assurance plan](WI_IP_AND_SUPPLY_CHAIN_ASSURANCE_PLAN_2026-11-29.md) defines contributor provenance, dependencies, SBOM, license, secret, brand and recovery evidence.

 
WI 3.0 JARVIS intake has a deterministic, side-effect-free `build_mission_contract()` primitive and a versioned schema. The separate authenticated `POST /api/owner/jarvis/mission-contract/propose` route binds structured fields to a verified FGT Founder Direct Line source and returns a non-persisting preview. A second authenticated `POST /api/owner/jarvis/mission-plan/propose` route now validates a bounded task DAG and persists a digest-bound inert plan in `AWAITING_APPROVAL` through the canonical MissionPlanDispatcher. A separate exact-digest FGT Owner dispatch action is required before tasks enter the queue. Natural-language interpretation, end-to-end approval/report UX and runtime-wide mission budgets remain open. Neither proposal endpoint invokes a worker or provider. See [MissionContract v1](WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md) and [Contract-to-Plan Bridge](WI_JARVIS_CONTRACT_TO_DISPATCH_BRIDGE_2026-11-29.md).

 
JARVIS MissionContract preview API:
- `POST /api/owner/jarvis/mission-contract/propose` binds a structured proposal to an authenticated FGT Founder Direct Line message, records the bounded `DRAFT_PLAN / PREPARE` audit check, and returns a non-persisting contract preview.
- `POST /api/owner/jarvis/mission-plan/propose` consumes the source-verified contract and a bounded task DAG, validates task scope/deliverables, acceptance coverage, risk/data ceilings and exact maximum antichain width, then persists an inert digest-bound plan in `AWAITING_APPROVAL`. It creates no queue entries and invokes no runtime/provider.
- The existing Owner dispatch endpoint remains the sole approval/queue transition and revalidates the plan digest and EventLedger evidence. Natural-language interpretation, progress UX, reviewer reservation and mission-wide runtime budget enforcement remain open.

 
## WI OS — Local-First Institutional Operating System (2026-11-29)

WI OS is the long-term architectural destination and an additive overlay over this roadmap. It does not replace phases 00–20, waves W0–W11, AOS-0–11 or the WI 3.0 stages; their denominators and acceptance records remain separate.

- [WI OS Master Architecture & Engineering Constitution 1.0](WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md) — eight planes and 40 capability families.
- [WI OS Evolutionary Programme and Wave Crosswalk](WI_OS_EVOLUTIONARY_PROGRAM_AND_WAVE_CROSSWALK_2026-11-29.md) — WI-OS-00–12 and dependency-ordered stages.
- [WI OS Local-First, Hybrid & Offline Operations Runbook](WI_OS_LOCAL_FIRST_HYBRID_AND_OFFLINE_OPERATIONS_2026-11-29.md) — Windows host, resource profiles, offline and recovery behavior.
- [WI OS Master Execution Prompt](WI_OS_EXECUTION_PROMPT_MASTER_2026-11-29.md) — repository inspection, non-destructive implementation and verification rules.

The first certification target is WI Local Core, followed by Offline Safe and Hybrid. WI OS is a user-space application platform on Windows/Linux hosts, not a custom general-purpose OS kernel. This section adds no acceptance controls and closes no existing phase or wave. No tests, local install, worker/provider activation or deployment are claimed.


## Approved WI expansion register and master crosswalk — 2026-11-30

The WI-specific expansion inventory is approved **for planning and documentation**, and is maintained in [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md).

This register reconciles the 16 WI-AOS capabilities, AOS-0–11 (12 waves), WI 3.0 (six stages and **24** A1–F4 work packages), GDI (20 domains and **11** GDI-00–GDI-10 work packages), JARVIS, Agent Society/Academy/Foundry, Virtual Infrastructure Layer, quantitative research, ten candidate divisions and fifteen shared operating functions.

The correction from 18 to 24 WI 3.0 packages and from 10 to 11 GDI packages is arithmetic/documentation reconciliation; no workstream or acceptance denominator is added. Phases 00–20 remain the only canonical top-level roadmap sequence. AOS and WI 3.0 remain separate overlay denominators. The register is WI-only and explicitly excludes Whetzy's D01–D15 and WCE scope.

**Approval boundary:** approved planning scope does not authorize code implementation, new dependencies, paid services, external credentials, provider/worker activation, external communications, production deployment, payments, custody or live financial execution. Those remain independently gated. Source code already present is classified as extension/integration/verification work, not presumed missing.
