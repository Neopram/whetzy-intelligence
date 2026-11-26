# WI 2.0 — Deep Research, Architecture, Security & Operational Readiness Audit

**Fecha de corte:** 26 de noviembre de 2026  
**Repositorio:** Neopram/whetzy-intelligence  
**Rama de código principal:** feature/master-continuation-execution-program  
**SHA PR #14 observado:** 7fcddc1e44982c465640d137125a5c16dd96548f  
**Rama de transformación:** program/wi-2.0-master-transformation  
**SHA PR #20 observado:** 916a6c7e887b3d1601d18f81725763cade89d07d  
**Rama de auditoría:** audit/wi-code-reality-and-closure-plan  
**SHA PR #23 observado antes de este informe:** 9200ac67e0d7fd8eb92f68c16781327ef3ce47d5  
**Tipo:** auditoría estática profunda, arquitectura, seguridad, gobierno, integridad y readiness.  
**Estado:** análisis; no es certificación, aceptación de capacidades ni autorización de producción.

> **Veredicto ejecutivo:** WI tiene una base técnica real y sofisticada en identidad Owner, sesiones revocables, políticas default-deny, colas con leases y fencing, persistencia SQLite, contratos de coordinación, infraestructura de contabilidad y segregación de datos personales. Sin embargo, todavía no se comporta como una institución autónoma conectada, verificada y operable. El estado correcto es **plataforma local avanzada en construcción, con servicios parciales y activación intencionalmente dormida**. No existe evidencia suficiente para declarar runtime autónomo integrado, ingresos autónomos, operaciones financieras reales o readiness de producción.

---

# 0. Cómo leer este informe

Este documento separa cinco niveles que nunca deben confundirse:

1. **Diseñado/documentado:** existe un contrato, política o plan.
2. **Implementado:** existe código que pretende realizar el comportamiento.
3. **Integrado:** el código está compuesto en un flujo operativo real.
4. **Probado:** hay una ejecución reproducible sobre un SHA conocido y resultados archivados.
5. **Operable:** se demuestra despliegue, monitorización, recuperación, backup/restore, ownership y operación sostenida.

Un archivo de test cuenta como test authored, no como test ejecutado. Una ruta en un inventario no demuestra que su contrato esté probado. Un módulo importable no demuestra que esté conectado a Mission Control ni al runtime. Una fila PASS en un registro antiguo no reemplaza una ejecución verificable en el head actual.

## 0.1. Clasificación de evidencia

| Clase | Significado |
|---|---|
| CONFIRMED-SOURCE | Visto directamente en código/configuración del SHA citado. |
| CONFIRMED-STRUCTURE | Relación entre ramas/PR/archivos verificada con metadata o comparación GitHub. |
| AUTHORED-NOT-RUN | Test o criterio escrito, sin evidencia de ejecución válida. |
| STATIC-FAILURE-PREDICTION | La inspección demuestra una contradicción; se predice fallo, no se afirma ejecución. |
| LIKELY | Evidencia consistente, falta una comprobación decisiva. |
| POTENTIAL | Riesgo plausible pendiente de reproducción/análisis completo. |
| NOT-REPRODUCED | No se reproduce dentro del alcance inspeccionado; no prueba inexistencia universal. |
| UNKNOWN/BLOCKED | Evidencia insuficiente o falta de acceso de ejecución. |

## 0.2. Límites materiales

- Se inspeccionaron ramas, metadata de PR, ficheros de código, configuraciones, tests y documentos críticos del repositorio privado.
- Se realizó análisis semántico de módulos seleccionados: runtime, policy, scheduler, Mission Control, identity, coordination, accounting, vault, portfolio, bootstrap, profiles, model orchestration, agent economy y token readiness.
- Se inspeccionaron registros de aceptación, crosswalk de controles, topología PR y CI.
- Se consultaron fuentes oficiales UE para aplicabilidad legal citada en la sección 12.
- **No se ejecutó el conjunto local de tests** en un checkout local fijado a SHA. No hay aquí runner Python/Node de confianza ni resultado CI accesible para el head auditado.
- No se ejecutó fuzzing, SAST/DAST, análisis dinámico de red, browser E2E, concurrency stress, mutation testing, backup restore, disaster-recovery drill, SBOM/CVE scan ni pentest.
- El inventario previo del PR #23 registra 135 módulos Python, 142 ficheros de tests, 1.015 métodos, 125 documentos y 51 JSON. Esta pasada no recontó cada path de forma independiente.
- El endpoint de estado combinado de commits devolvió HTTP 403 por permisos de integración. La consulta workflow-runs utilizada filtra runs disparadas por PR y primera página; lista vacía no significa CI verde ni que no existan otros runs.
- El informe es técnico, no asesoramiento jurídico, dictamen de auditoría externa, prueba de ausencia de vulnerabilidades ni certificado.

---

# 1. Snapshot ejecutivo del repositorio

## 1.1. Estado de transformación WI 2.0

El archivo config/wi_2_0_transformation_acceptance.json del PR #20 registra:

- 12 oleadas: W0–W11.
- 18 capacidades: CAP-01–CAP-18.
- 0 de 18 capacidades aceptadas.
- W0–W10: IN_PROGRESS.
- W11: BLOCKED.
- CAP-07: NOT_STARTED.
- CAP-14: BLOCKED.
- Las restantes capacidades están IN_PROGRESS.

El registro tiene dominios de aceptación y criterios por capacidad. Que una capacidad tenga 55 referencias de evidencia y 31 criterios no significa que esos 31 criterios estén aprobados o ejecutados.

### 1.1.1. Estado por capacidad

| CAP | Nombre abreviado | Oleada primaria | Estado | Evidencias listadas | Criterios |
|---|---|---:|---|---:|---:|
| CAP-01 | Runtime institucional y departamentos | W1 | IN_PROGRESS | 55 | 31 |
| CAP-02 | JARVIS executive intelligence | W2 | IN_PROGRESS | 23 | 20 |
| CAP-03 | Memoria y evolución controlada | W3 | IN_PROGRESS | 5 | 7 |
| CAP-04 | Agent Academy | W4 | IN_PROGRESS | 5 | 10 |
| CAP-05 | Opportunity Engine | W5 | IN_PROGRESS | 4 | 5 |
| CAP-06 | Business Studio | W6 | IN_PROGRESS | 1 | 3 |
| CAP-07 | External Agent Marketplace | W6 | NOT_STARTED | 0 | 3 |
| CAP-08 | Agent DAO / contribution economy | W7 | IN_PROGRESS | 1 | 3 |
| CAP-09 | Token ecosystem / launch readiness | W9 | IN_PROGRESS | 2 | 4 |
| CAP-10 | Operaciones financieras y accounting | W8 | IN_PROGRESS | 2 | 3 |
| CAP-11 | Founder personal portfolio intelligence | W10 | IN_PROGRESS | 1 | 3 |
| CAP-12 | Institutional Capital Intelligence | W10 | IN_PROGRESS | 4 | 3 |
| CAP-13 | Seguridad, custody y controles de riesgo | W1 | IN_PROGRESS | 24 | 23 |
| CAP-14 | Producción, integración y recuperación | W11 | BLOCKED | 11 | 10 |
| CAP-15 | Founder-Owned Autonomous Wealth & Revenue | W5 transversal | IN_PROGRESS | 10 | 8 |
| CAP-16 | Portfolio institucional, operating model y digital twin | W0 | IN_PROGRESS | 10 | 34 |
| CAP-17 | Autonomous Commerce & Distribution | W6 | IN_PROGRESS | 6 | 22 |
| CAP-18 | Adaptive Institution / Workforce / Evolution | W4 transversal | IN_PROGRESS | 5 | 38 |

**Lectura correcta:** la arquitectura de aceptación está más avanzada que la evidencia de cierre. No debe inferirse progreso operativo a partir del tamaño de arrays evidence/acceptance.

## 1.2. Recuento de controles heredados y crosswalk

El registro heredado config/master_continuation_acceptance.json del PR #14 presenta 205 registros:

| Estado del inventario heredado | Registros |
|---|---:|
| PASS heredado | 3 |
| IN_PROGRESS | 130 |
| NOT_STARTED | 72 |
| **Total** | **205** |

No se reinterpretan esos tres PASS como aceptaciones actuales. El registro está fechado el 24 de noviembre y parte de las evidencias referencia commits anteriores al head actual del PR #14.

El crosswalk config/legacy_control_to_capability_crosswalk.json del PR #20 tiene SHA d2cd8ee81800fb3874fb3c73867a68e2b9a1346a:

- 205 registros de origen.
- 204 IDs distintos.
- Una colisión de ID: G6-16, preservada como G6-16#1 y G6-16#2.
- 205/205 están PROPOSED_NOT_INDEPENDENTLY_ACCEPTED.
- El documento se declara PROPOSED_CROSSWALK_NOT_ACCEPTED.
- Todos los registros tienen una CAP y wave primaria; hay links secundarios.
- CAP-15 y CAP-18 reciben controles heredados como links secundarios, pero no tienen asignaciones primarias propias en ese crosswalk. Puede ser correcto por su carácter transversal, pero necesita justificación y criterios nativos inequívocos.
- CAP-13 aparece como vínculo secundario en 183 registros: es una dimensión transversal muy amplia, pero existe riesgo de doble contabilización si se suman links secundarios como controles independientes.

Distribución de asignación primaria por oleada:

| Wave | Controles primarios |
|---|---:|
| W0 | 24 |
| W1 | 25 |
| W2 | 17 |
| W3 | 20 |
| W4 | 20 |
| W5 | 14 |
| W6 | 11 |
| W7 | 7 |
| W8 | 26 |
| W9 | 10 |
| W10 | 20 |
| W11 | 11 |
| **Total** | **205** |

Distribución primaria por CAP:

| CAP | Controles primarios |
|---|---:|
| CAP-01 | 13 |
| CAP-02 | 17 |
| CAP-03 | 20 |
| CAP-04 | 20 |
| CAP-05 | 14 |
| CAP-06 | 4 |
| CAP-07 | 4 |
| CAP-08 | 7 |
| CAP-09 | 10 |
| CAP-10 | 26 |
| CAP-11 | 5 |
| CAP-12 | 15 |
| CAP-13 | 12 |
| CAP-14 | 11 |
| CAP-16 | 24 |
| CAP-17 | 3 |
| CAP-15 | 0 |
| CAP-18 | 0 |
| **Total** | **205** |

CAP-15 y CAP-18 tienen enlaces secundarios, pero cero asignaciones primarias. Debe resolverse si son capacidades transversales con criterios nativos independientes o si el crosswalk necesita filas propias que eviten doble contabilización.

## 1.3. Snapshot estructural anterior que requiere reconteo final

El inventario documental previo dentro del PR #23 registra:

| Métrica histórica | Recuento reportado |
|---|---:|
| Módulos Python en src | 135 |
| Ficheros de test | 142 |
| Métodos de test declarados | 1.015 |
| Documentos Markdown | 125 |
| Configuraciones JSON | 51 |

Estos números se conservan como **inventario previamente reportado**, no como una medición independiente nueva de cada path en el head actual. Deben regenerarse desde un checkout exacto antes de presentar una métrica final de código o cobertura.

## 1.4. Métricas que sí pueden calcularse

| Métrica | Valor | Interpretación |
|---|---:|---|
| Aceptación de capacidades | 0/18 = 0% | Ninguna CAP está aceptada en el registro maestro. |
| Crosswalk independientemente revisado | 0/205 = 0% | Los 205 registros siguen propuestos. |
| Colisiones de IDs heredados | 1 | Un ID se conserva con dos claves de origen. |
| CAP con evidencia listada cero | 1 | CAP-07. |
| CAP bloqueadas | 1 | CAP-14. |
| Oleadas bloqueadas | 1 | W11. |
| Perfiles de agente registrados | 39 | Son perfiles, no sesiones vivas. |
| Perfiles con runtime version assigned | 0/39 | Todos están unassigned. |
| Runtime principals autorizados en manifest | 0 | Manifiesto vacío por diseño. |
| Candidatos de modelo | 3 | Política de elegibilidad; no son proveedores activos. |
| Proveedores de investigación | 1 | Tavily, deshabilitado hasta setup Owner. |
| Rutas Mission Control | 198 | 113 GET + 85 POST; inventario estático. |
| Patrones sin literal coincidente en test HTTP central | 83/198 = 41,9% | Brecha de trazabilidad literal, no cobertura real demostrada. |
| Reviews en PR #14, #20, #23 | 0 | Sin review independiente enviada. |
| Review threads en PR #14, #20, #23 | 0 | Sin observaciones inline registradas. |

---

# 2. Estado actual del portfolio GitHub

## 2.1. Pull requests verificados

Todos los PR citados estaban abiertos, en Draft y sin merge en el momento de la inspección.

| PR | Head branch | Head SHA | Base | Base SHA | Commits | Archivos | Mergeable |
|---:|---|---|---|---|---:|---:|---|
| #8 | feature/knowledge-evidence-engine | 3962bbfdf18cc7aac6a70ab9e15ea5bd7fe6400f | main | bb51d49097b9f0c00734f32b4b05570a9b5349ec | 31 | 19 | false |
| #10 | feature/agent-runtime-execution-kernel | 2003636562d60da35fde1ba9e54193050638c771 | main | bb51d49097b9f0c00734f32b4b05570a9b5349ec | 62 | 26 | true |
| #11 | feature/autonomous-operations-layer | 5b9d763256bc96415e7abe0217ef72d6564dc384 | #10 branch | 554ad43a9e8d04e782cf8fc6f39d7bc4f1bf3822 | 16 | 15 | false |
| #12 | feature/continuous-intelligence-coordination | 5296279df29c3e0516bbe4c2eb934b1c62e79de1 | #11 branch | 5b9d763256bc96415e7abe0217ef72d6564dc384 | 15 | 13 | true |
| #13 | feature/ten-leap-institutional-platform | 36840f7c4444cb814cc1e42e609728094c32ce6c | #12 branch | 5296279df29c3e0516bbe4c2eb934b1c62e79de1 | 100 | 36 | true |
| #14 | feature/master-continuation-execution-program | 7fcddc1e44982c465640d137125a5c16dd96548f | #13 branch | 36840f7c4444cb814cc1e42e609728094c32ce6c | 2.014 | 292 | true |
| #15 | feature/universal-llm-orchestration | 2a6145880e71d22a6e3ea2e5f9af5dd7330c0690 | #14 branch | 668f17945ff281ea853a4c7cb75f42ce73c0ec92 | 20 | 7 | false |
| #16 | feature/founder-wealth-agent-economy | b2fd694a14425bb6a5825137161377cd956b5397 | #14 branch | 668f17945ff281ea853a4c7cb75f42ce73c0ec92 | 8 | 5 | false |
| #17 | feature/token-launch-market-agent | 59bcfec53f61f48c4d803015666955e6a06c44dd | #16 branch | b2fd694a14425bb6a5825137161377cd956b5397 | 5 | 4 | true |
| #18 | feature/token-agent-decimal-hardening | 4c37ae8137927c4e051acc1f5615d59e723d46b7 | #17 branch | 59bcfec53f61f48c4d803015666955e6a06c44dd | 4 | 2 | true |
| #19 | feature/wi-2.0-master-transformation | e5c8bfc98592e27dc6ebddb1e4d7e0bb7c77ccb6 | main | bb51d49097b9f0c00734f32b4b05570a9b5349ec | 2 | 2 | true |
| #20 | program/wi-2.0-master-transformation | 916a6c7e887b3d1601d18f81725763cade89d07d | main | bb51d49097b9f0c00734f32b4b05570a9b5349ec | 108 | 9 | true |
| #22 | feature/multichain-wallet-trading-intelligence | feea7ed5fa11d925d62998392c3368b4f2646e64 | #17 branch | 59bcfec53f61f48c4d803015666955e6a06c44dd | 2 | 2 | true |
| #23 | audit/wi-code-reality-and-closure-plan | 9200ac67e0d7fd8eb92f68c16781327ef3ce47d5 | #20 branch | 7977412a1ddf4e96fea48ff9f205f5a9598a6889 | 123 | 52 | true |

**Advertencia de integración:** mergeable=true no significa tests verdes, no significa reviews aprobadas y no significa que la rama esté actualizada semánticamente. En esta auditoría #8, #11, #15 y #16 aparecen con mergeable=false.

## 2.2. Problema de ancestry de los PR apilados

~~~mermaid
flowchart TD
    MAIN[main]
    P10[PR #10 Runtime Kernel]
    P11[PR #11 Autonomous Operations]
    P12[PR #12 Coordination]
    P13[PR #13 Institutional Platform]
    P14[PR #14 Master Continuation]
    P15[PR #15 Universal LLM Orchestration]
    P16[PR #16 Founder Wealth / Agent Economy]
    P17[PR #17 Token Launch Agent]
    P18[PR #18 Decimal Hardening]
    P22[PR #22 Multichain Specification]
    P20[PR #20 Master Transformation]
    P23[PR #23 Audit]
    MAIN --> P10 --> P11 --> P12 --> P13 --> P14
    P14 --> P15
    P14 --> P16 --> P17 --> P18
    P17 --> P22
    MAIN --> P20 --> P23
~~~

El diagrama representa las bases observadas, no una instrucción para fusionar en ese orden sin diff review.

- #15 y #16 tienen base 668f17945ff281ea853a4c7cb75f42ce73c0ec92, un ancestor histórico del #14. El head actual del #14 está 1.994 commits más adelante de esa base. Los cambios de #15/#16 deben analizarse como overlays antiguos sobre el tronco; no asumir que son hijos lineales del head actual.
- #17 depende de #16; #18 depende de #17; #22 también depende de #17. La integración requiere reconstruir los commits exclusivos de cada rama y resolver overlays respecto del #14 actual.
- #23 tiene base 7977412a1ddf4e96fea48ff9f205f5a9598a6889, mientras #20 ha avanzado hasta 916a6c7e887b3d1601d18f81725763cade89d07d. La comparación indica divergencia: #23 conserva 123 commits propios y está 22 commits detrás del head actual de #20. No se debe integrar #23 en su estado actual sin reconciliar su contenido documental con el programa actualizado.
- #19 y #20 representan dos propuestas del programa maestro sobre main. #20 tiene más contenido, registro CAP/oleadas y crosswalk; es candidato a fuente canónica, pero solo después de comparación semántica con #19 y documentos restantes. No borrar #19 sin preservar aportaciones únicas.

## 2.3. Reviews y checks

- PR #14: cero reviews, cero review threads.
- PR #20: cero reviews, cero review threads.
- PR #23: cero reviews, cero review threads.
- El endpoint de estado combinado devolvió 403 por permisos de la integración.
- La consulta workflow runs para el head de #14 devolvió lista vacía con una API que filtra runs de PR y primera página. No es evidencia de éxito ni inexistencia.
- El registro maestro conserva runs históricos fallidos antes de ejecutar steps, con runner sin asignar o metadata insuficiente; la causa raíz subyacente no está confirmada.

**Acción de W0:** no continuar integraciones masivas hasta construir un manifiesto de commits, archivos exclusivos, archivos compartidos, migraciones, pruebas y reviewers por cada PR.

---

# 3. Arquitectura real: del dibujo a los caminos de ejecución

## 3.1. C4 — Contexto del sistema

~~~mermaid
flowchart LR
    F[Founder / FGT Owner]
    UI[Headquarters UI local]
    MC[Mission Control loopback HTTP]
    RT[RuntimeHost dormido / opt-in]
    DB[(SQLite institutional)]
    FP[(SQLite Founder Personal)]
    AQ[(SQLite Institutional Research)]
    P[Policy / Identity / Sessions]
    A[AgentRuntime]
    M[ModelGateway / adapters]
    T[ToolRegistry]
    W[Whetzy Governance Gateway]
    EX[External providers disabled]
    F --> UI --> MC
    MC --> P
    MC --> RT
    RT --> A
    A --> P
    A --> M
    A --> T
    RT --> DB
    P --> DB
    RT --> FP
    RT --> AQ
    MC --> W
    M -. only after Owner terms/setup .-> EX
~~~

**Conclusión de contexto:** la aplicación se comporta como sistema local-first con UI web servida desde Mission Control, servicios SQLite y composición runtime opt-in. La UI es una proyección de registros; no demuestra presencia, habilidad ni ejecución de agentes.

## 3.2. Contenedores y componentes principales

| Componente | Evidencia | Estado observado |
|---|---|---|
| Mission Control HTTP | src/wi/mission_control.py | Servidor local loopback; concentra GET/POST, sirve UI y conecta algunos servicios. |
| Headquarters UI | ui/index.html, ui/app.js, ui/wealth-capital.js | UI rica; no se hizo browser E2E. |
| Owner identity/session | src/wi/owner_auth.py | Sesiones HMAC cortas, nonce persistido, revocación y key fingerprint. |
| Runtime composition | src/wi/runtime_host.py | Construcción opt-in y dormida; config vacía/no lista bloquea ejecución. |
| AgentRuntime | src/wi/runtime.py | Un paso acotado: consume tarea, hace una generación, produce artefacto y lo remite a revisión. |
| PolicyEngine | src/wi/policy.py | Grants default-deny, autorización, approvals exactas R3/R4 y audit; parte del contrato R3/R4 no llega al runtime completo. |
| TaskScheduler | src/wi/scheduler.py | Cola con leases, fencing tokens, límites de duración y transiciones atómicas con EventLedger si comparten DB. |
| CoordinationFabric | src/wi/coordination.py | Mensajería y threads con ACL por participante/compartimento; cuerpos almacenados en texto plano. |
| EventLedger | src/wi/ledger.py | Registro de eventos/hashes; no equivale por sí solo a almacenamiento externo inmutable. |
| ArtifactVault | src/wi/artifact_vault.py | Vault con provider de cifrado inyectado; falla cerrado sin proveedor. |
| Academy/Knowledge | RuntimeHost composition | Primitivas de Academy y KnowledgeRegistry; contratos de persistencia/atomicidad pendientes. |
| Finance/Accounting | src/wi/accounting.py | Primitiva de doble partida; no es ledger estatutario ni prueba de tesorería real. |
| Founder personal | src/wi/founder_portfolio_snapshots.py | DB/vault separados; Owner-only; cifrado requerido. |
| AQIL research | src/wi/aqil_research_pipeline.py | Investigación/paper-first; no hay backtest/market-data operativo demostrado. |
| Model orchestration (PR #15) | src/wi/model_orchestration.py | Router y cuotas en rama independiente; no confundir con AgentRuntime integrado. |
| Agent economy (PR #16) | src/wi/agent_economy.py | ContributionLedger primitive; requiere fachada autenticada; sin settlement API. |
| Token agent (#17/#18) | src/wi/token_launch_agent.py | Investigación/paper orders con Decimal; no blockchain/wallet/issuer live. |
| Multichain (#22) | plantilla + especificación | Diseño, no adaptadores ejecutables. |

## 3.3. Caminos reales y límites de autonomía

~~~mermaid
sequenceDiagram
    participant O as Founder / FGT
    participant MC as Mission Control
    participant P as Policy + Identity
    participant S as Scheduler
    participant A as AgentRuntime
    participant G as ModelGateway
    participant V as ArtifactVault
    participant R as Independent Review
    O->>MC: Crear mandato/tarea
    MC->>P: Autenticar y autorizar
    P-->>MC: Permitido / denegado
    MC->>S: Tarea ya aprobada
    A->>S: Claim con identidad de Agent
    S-->>A: Lease + fencing token
    A->>G: Una generación acotada
    G-->>A: Una respuesta
    A->>V: Persistir artefacto protegido
    A->>S: Submit for review
    S-->>R: Estado AWAITING_REVIEW
    Note over A,G: No existe un bucle integrado plan-tool-observe-reason completo en este camino.
~~~

El protocolo de prompting usado para ingeniería del repositorio no debe confundirse con un runtime GPT autónomo. El protocolo describe inspección/implementación/testing/revisión humana; AgentRuntime actualmente ejecuta una generación por tarea, no un loop genérico de tool-calling.

### 3.3.1. Runtime: positivo y pendiente

**Positivo:**
- Agent principals ligados a versión y departamento.
- Tareas aprobadas antes de entrar al scheduler.
- Leases temporales con tokens opacos; fencing contra workers caducados.
- Resource budgets y cuotas de solicitudes.
- Resultados en artefactos protegidos y estado AWAITING_REVIEW.
- Cancelación parcialmente cooperativa, sujeta a capacidad del adapter.

**Pendiente:**
- Runtime principal habilitado y asignado a perfiles reales.
- Configuración de modelos/adapters probados y con términos revisados.
- Enlace probado entre tool approvals exactas y llamada de herramienta.
- Loop de herramientas con límites de pasos, tokens, latencia, coste, egress y cancelación.
- Evidencia reproducible de errores externos, incertidumbre, reintentos, rollback y reconciliación.
- Verificación de que una aprobación citada es una decisión ratificada, no una cadena no vacía.

---

# 4. Topología de confianza y segregación de dominios

## 4.1. Trust boundaries

~~~mermaid
flowchart TB
    subgraph LOCAL["Host local / entorno confiable limitado"]
      B[Browser UI]
      MC[Mission Control]
      OWN[OwnerSessionAuthority]
      AG[RuntimeSessionAuthority]
      POL[PolicyEngine]
      DB1[(Institutional DB)]
      DB2[(Founder Personal DB)]
      DB3[(Institutional Research DB)]
      VAULT[ArtifactVault + encryption provider]
      BUS[CoordinationFabric]
      TOOLS[Tool adapters]
    end
    subgraph PUBLIC["Datos públicos / proveedores externos"]
      WEB[Web sources / Tavily]
      LLM[Model providers]
      MKT[Public market / chain feeds]
    end
    subgraph SEPARATE["Otros dominios"]
      WH[Whetzy — separate product/repo/data]
      WALLET[Founder wallets — no default connection]
    end
    B -->|HTTP loopback + bearer| MC
    MC --> OWN
    MC --> AG
    MC --> POL
    MC --> DB1
    MC --> BUS
    MC --> TOOLS
    MC --> VAULT
    MC --> DB2
    MC --> DB3
    TOOLS -.-> WEB
    TOOLS -.-> LLM
    DB3 -. future read-only .-> MKT
    MC -. scoped, owner-gated proposal path .-> WH
    DB2 -. never share keys .-> WALLET
~~~

La segregación lógica Founder Personal, Institutional Research y Whetzy es una buena decisión arquitectónica. Para considerarla segura, autorización debe aplicarse en cada consulta/artefacto/operación y en los límites del almacenamiento, no solo en nombres de carpetas, UI o documentación.

## 4.2. Founder Personal vs Institutional Research vs Whetzy

| Dominio | Ruta/store observado | Principio | Riesgo residual |
|---|---|---|---|
| WI Institutional | DB operacional y EventLedger | Principal verificado + policy/department/compartment | Algunas primitivas internas aceptan IDs desde caller; requieren fachada. |
| Founder Personal | founder_personal/founder_personal.sqlite3 y vault propio | Solo sesión Owner FGT; agentes bloqueados | Intake puede crear artefacto antes de escribir snapshot row; falta reconciliación tras crash. |
| Institutional Research | institutional_research/aqil_market_data.sqlite3 | Owner research y paper operations; feeds disabled/default-deny | Integración de datos, permisos/licencias y backtest no acreditados. |
| Whetzy | Whetzy Governance Gateway | Grant temporal exacto por Owner, repo/ref/resource, lectura solamente | El gateway no hace fetch por sí mismo; no es integración operativa ni abre el repo por default. |
| Wallets personales | No conectadas por defecto | Lectura consentida si se configura aparte; nada de signing/custody | No hay adapter externo activo que auditar dinámicamente. |

### 4.2.1. Whetzy boundary

src/wi/whetzy_gateway.py exige sesiones Owner y Runtime, fija el repositorio Neopram/whetzy, restringe recursos y operación a lectura, exige SHA de 40 caracteres, entorno github_read_only, expiry, quota y request ID para replay. También bloquea clases personales, financieras, secretas y desconocidas.

Es una frontera de gobierno bien planteada. No debe activarse por el mero hecho de existir. Mantener:
- no fetch ni acceso sin grant exacto;
- sin acceso a datos personales, wallet, clientes o secrets;
- sin write, issues, merges ni cambios a producción;
- cada grant ligado a actor, objetivo, ref inmutable, propósito, clase, expiración y límite de llamadas;
- cualquier extensión requiere aprobación Owner independiente.

---

# 5. Seguridad de Mission Control: corrección del expediente

## 5.1. Hallazgo anterior retirado

La auditoría inicial Batch 17 afirmaba que varias lecturas internas sensibles eran públicas en loopback. La rectificación docs/WI_MISSION_CONTROL_AUTHORIZATION_AUDIT_ERRATA_2026-11-26.md y la inspección del head actual de PR #14 obligan a retirar esa afirmación para las rutas examinadas.

En el head 7fcddc1e44982c465640d137125a5c16dd96548f:
- src/wi/mission_control.py (blob SHA 306bb2a38862225f6edb1db6ff6d944d6665c2c8) construye un set de rutas Owner-only en do_GET.
- La guardia exige token bearer verificado y rol OWNER.
- Falta de token/token inválido: HTTP 401.
- Principal autenticado no-Owner: HTTP 403.
- Rutas sensibles inspeccionadas incluyen events, agents, tasks, missions, presence, runtime resources/status/runs, coordinación, Academy audit, wallet readiness, learning summary y prefixes de Whetzy/institution/operations/research/runtime.
- La ruta de eventos por agente se guarda por patrón /api/agents/{id}/events.
- tests/test_mission_control.py incluye test_sensitive_read_apis_require_owner_and_deny_agent_principals, que lista 23 rutas y codifica 401 anónimo, 403 Agent, 200 Owner.

**Estatus:** NOT_REPRODUCED como bypass anónimo en ese SHA; la implementación de autorización está presente. El test está authored, no ejecutado. No marcar PASS hasta ejecutarlo en SHA candidato.

## 5.2. Health endpoint

GET /api/health queda fuera del Owner-only allowlist y devuelve una proyección limitada:
- service/status;
- owner_mutations policy;
- validez de chain y event count;
- runtime not started;
- external connectors disabled.

Debe mantener allowlist explícita y tests que rechacen IDs privados, errores de tareas, payloads de eventos, approval references, registros business/research, secretos, paths o argumentos de proceso. No debe ser endpoint de telemetría interna indiscriminada.

## 5.3. POST: Origin y demás controles

En el head inspeccionado do_POST:
- rechaza Host no admitido;
- exige header Origin;
- requiere esquema HTTP y host idéntico al Host de la petición;
- rechaza path, query, fragment, userinfo y passwords en Origin;
- después ejecuta validación bearer/rol en rutas específicas;
- algunas operaciones limitan Content-Length y exigen schemas de campos exactos.

Por tanto, el hallazgo anterior que decía que Origin era opcional está obsoleto en este SHA. Pero Origin no es autenticación. Un proceso local puede formar una solicitud HTTP con Origin y Host correctos. Los controles que deben probarse por ruta son:
- principal válido;
- rol y permiso/capacidad exacta;
- compartimento y data class;
- schema estricto, tamaño y tipo;
- idempotencia y protección de replay;
- audit event y correlation ID;
- atomicidad entre estado de negocio y ledger;
- mapping 400/401/403/404/409/429/503/500;
- sanitización de excepciones;
- límites de frecuencia y recursos.

## 5.4. Cobertura de rutas

El inventario estático extrae:
- 200 condiciones de ruta observadas;
- 198 pares method + path-pattern únicos;
- 113 GET;
- 85 POST;
- 72 métodos de test declarados en tests/test_mission_control.py;
- 135 strings literales únicos que contienen /api/;
- 83 patrones (35 GET y 48 POST) sin literal coincidente en ese archivo.

Los 83 no son automáticamente rutas sin test: pueden estar cubiertos por pruebas de servicio o rutas dinámicas. Sin embargo, constituyen una brecha real de trazabilidad. Cada uno debe tener prueba HTTP directa o justificación documentada de prueba indirecta.

### 5.4.1. Matriz mínima que falta

Cada una de las 198 filas debe incluir:

| Campo | Qué debe quedar probado |
|---|---|
| method/path | HTTP method y path exacto/prefix/variable |
| handler symbol | símbolo y línea del dispatch |
| auth class | public-local / Owner / Agent / service |
| permission | rol + capability/scope + exact resource |
| compartment | dominio y data class |
| request schema | campos, tipos, required/optional, max size |
| response schema | contrato, redaction y campos secretos excluidos |
| UI consumer | función y página/acción que invoca la ruta |
| direct test | test HTTP y fixtures |
| indirect test | prueba de servicio, con justificación |
| state mutation | tipo de write y transacción |
| audit | evento, actor derivado, correlation ID |
| replay | idempotency key, duplicate/mismatch semantics |
| rate/resource | rate limit, body limit, request timeout |
| failures | mapping de errores y sanitización |

---

# 6. Seguridad independiente: threat model STRIDE

## 6.1. Escala de prioridad

- **P0:** detiene toda activación externa/live o exige contención inmediata por riesgo crítico demostrado.
- **P1:** bloquea aceptación de capability o activación de la superficie afectada.
- **P2:** cierre requerido para operación robusta o ampliación de alcance.
- **P3:** hardening/documentación/optimización que no abre por sí sola una capacidad crítica.

En esta revisión no se confirma un bypass anónimo global de Mission Control en el SHA de PR #14 inspeccionado. Los P1 siguientes son principalmente integridad, autorización de primitivas, confidencialidad at-rest, contrato de tests y cierre de integración, no una afirmación de explotación remota confirmada.

## 6.2. Registro de riesgos prioritarios

| ID | Prioridad | Hallazgo | Evidencia | Riesgo/impacto | Acción |
|---|---|---|---|---|---|
| SEC-01 | P1 | Body de mensajes de coordinación se persiste como texto plano | src/wi/coordination.py SHA 299a12165c5f1031e953e4754c46fc0148d78d0e | ACL en ejecución no protege volcado, backup o lectura SQLite. No guardar datos personales/financieros/secretos sin cifrado. | Añadir data-class policy y cifrado autenticado at-rest o limitar canal a datos no sensibles con validación en write path. |
| SEC-02 | P1 | owner_approval_ref no se resuelve a decisión ratificada en RuntimeHost | src/wi/runtime_host.py SHA 0f764d557adc4ed0b1d07d476e146ae694369c7c | Una referencia opaca no prueba decisión Owner válida, scoped y no revocada. | Resolver contra registro canónico de decisiones, actor FGT, scope, expiración, versión y revocación. |
| SEC-03 | P1 | ContributionLedger de PR #16 acepta reviewer_id y owner_id como strings caller-supplied | src/wi/agent_economy.py SHA 9606bda54afbcf5e0185a739efb736c3705fdcf0 | La primitiva no autentica actores por sí misma. | No exponer directamente; crear fachada que derive actor desde token verificado y aplique segregación de funciones. |
| SEC-04 | P1 | Integración R3/R4 incompleta entre PolicyEngine y ejecución de tools | src/wi/policy.py SHA ec59890a6893e26ec189a1f018aeb6197b5970a2; src/wi/runtime.py SHA 787e4219ae48464d54a7e791ff79cba43e6a2e4f | Aprobación exacta requiere target/scope/nonce; el camino runtime de tools no cierra contrato completo. | Mantener tool loop y tools privilegiadas apagadas hasta API autenticada, consumption one-shot y pruebas negativas. |
| SEC-05 | P1 | Matriz de autorización de 198 rutas no completada | Route inventory SHA 1f921c824b367ba579448985cdde72a3eb5bf94c | Se conoce protección GET base y Origin POST, pero faltan 198 contratos integrales. | Completar trazabilidad y tests antes de exponer funcionalidad adicional. |
| SEC-06 | P1 | No existe ejecución de tests/independent reviews verificada en esta auditoría | PR #14/#20/#23, reviews=0 | No hay evidencia de aceptación técnica en SHA estable. | Correr suite con Python 3.12 y Node 20; archivar raw logs y SHA; reviewer independiente. |
| SEC-07 | P1 | Config de departamentos no coincide con control policy | departments.json SHA 79640c2bf150260ab4bc4cde5b56d9b3e4bda104; department_controls.json SHA ceafbf66c0fc16ca2d24e773c52d4f6cc8c28c60 | Ocho departamentos sin mapping; un control huérfano aqil; posibilidad de policy incompleta. | Unificar catálogo canónico, asignar policy a cada departamento y rechazar orphan config. |
| SEC-08 | P1 | Bootstrap de perfiles contradice ProfileStore | bootstrap.py SHA 17d07d27f181b3acf5176ede128c5ff24bdff226; profiles.py SHA 719842ab5719d93a6d1cb8d28416477506851691 | Primer bootstrap fresh falla al crear runtime_version=unassigned; camino existente llama método legacy deshabilitado. | Cambiar bootstrap a operación autenticada explícita con runtime version válida y pruebas fresh/idempotent. |
| SEC-09 | P1 | Perfiles de agentes no son runtime principals activos | agents.json SHA aceebbdaddbf6cd3a003955633b33b73f1ed49be; runtime_principals.json SHA 956869b652a3544cba799ff6ff220ca283d1619f | 39/39 perfiles unassigned; manifest de principals vacío. | No representar perfiles como online. Habilitar agentes solo por evaluación y aprobación individual. |
| SEC-10 | P1 | Snapshot personal crea artefacto y después row de snapshot en otra transacción/store | founder_portfolio_snapshots.py SHA 898a6f8c49ba55120dbaebf75c1f8ba86b8cb394 | Crash entre pasos puede dejar artefacto huérfano o metadata incompleta. | Intake state machine, operation ID, reconciler, orphan sweeper y recovery tests. |
| SEC-11 | P2 | Artefacto file + DB metadata no es una única transacción de filesystem | artifact_vault.py SHA 64e994c0a865b35f3a0c9659dd65e92214713970 | Crash duro puede dejar archivos huérfanos, aunque errores ordinarios tienen limpieza. | Reconciliación startup, manifiesto, backup y restore test. |
| SEC-12 | P2 | Test RuntimeHost puede fallar antes del assertion por fixtures incompletos | test_runtime_host.py SHA b6142c232c11ae54ce2684cfdcfc358daf1fbac8 | Factory lee catálogo de departamentos y skills antes del guard de principals; test fixture solo crea manifest. | Fixtures herméticos con árbol de config mínimo; test explícito de cada orden de fallo. |
| SEC-13 | P2 | Health endpoint público necesita allowlist de campos y test de ausencia de datos sensibles | mission_control.py SHA 306bb2a38862225f6edb1db6ff6d944d6665c2c8 | Respuesta actual reducida; no se encontró evidencia de test de campos prohibidos en esta pasada. | Schema allowlist y test de redaction. |
| SEC-14 | P2 | Hash chain local no es inmutabilidad frente a administrador de DB | EventLedger y triggers SQLite; revisar SHA correspondiente antes de aceptar | Usuario local con acceso de fichero puede modificar store y recomputar historia. | Firmas externas o snapshots WORM/append-only, anchoring y restore drills. |
| SEC-15 | P2 | CI no se dispara por todas las ramas de programa/auditoría | ci.yml SHA 1d2017e9a87402d50502858f3b09060db51cb8f2 | Push filters incluyen feature/**, etc., pero no audit/** ni program/**; PR filter solo main. La auditoría #23 basea en program/**. | Añadir trigger de bajo coste/zero-spend controlado o documentar verificación local obligatoria; no crear gasto sin Owner. |
| SEC-16 | P2 | Verificador local solo hace node --check ui/app.js | verify_local.py SHA 2f660778f3a6459b295f03021b069eedcaa41225 | ui/index.html carga también wealth-capital.js; otros entrypoints pueden quedar fuera. | Enumerar JS distribuidos y validar sintaxis/build; browser test si procede. |
| SEC-17 | P2 | Inventario y matriz de rutas tienen claims históricos incompatibles con errata | Audit index SHA ae9f036d1a7bbd91a6462e2a3ff088ef1a965756; route inventory SHA 1f921c824b367ba579448985cdde72a3eb5bf94c | Se siguen listando GETs sensibles como públicos y Origin opcional pese a la corrección. | Marcar findings viejos como superseded y actualizar índice/route inventory desde SHA exacto. |
| SEC-18 | P2 | Snapshot baseline del PR #20 no coincide con base SHA actual de main | PR #20 metadata base SHA bb51d490...; baseline conserva main SHA 3390553... | Snapshot de programa obsoleto respecto de GitHub actual. | Rebaselinar branch/main SHA y conservar baseline anterior como histórico. |
| SEC-19 | P3 | PR #19 y #20 duplican programa maestro | PR metadata y paths cambiados | Riesgo de decisiones duplicadas y discrepancias. | Consolidar semánticamente en registro canónico preservando aportaciones. |
| SEC-20 | P3 | Model orchestration / Agent Economy / token specification son ramas independientes | PR #15–#18, #22 | Módulos útiles no equivalen a integración con RuntimeHost/MC. | Integrar solo después de resolver ancestry, caller auth y test gates. |

## 6.3. STRIDE resumido

| Amenaza | Superficie | Estado observado | Controles existentes | Residual / trabajo |
|---|---|---|---|---|
| Spoofing | Owner/Agent sessions | Owner HMAC sessions presentes; Agent principal manifest vacío | TTL, signature, nonce DB, revoke, key fingerprint | Ejecutar rotation/replay/restart tests; mapear todas las rutas. |
| Tampering | SQLite, EventLedger, artefactos | Transactional primitives y triggers; vault protegido si adapter existe | BEGIN IMMEDIATE, IDs/hash, immutable triggers | No es tamper-proof ante acceso al archivo; anchoring y restore. |
| Repudiation | Approval refs, review, audit | Eventos y references, pero parte de identidad en primitives por string | owner-session, ledger events | Derivar actor de principal; decisión ratificada/resoluble; reviewer independiente. |
| Information disclosure | Coordination body, personal portfolio, prompts, model providers | Coordination body plaintext; Founder vault fail-closed | Compartments, PUBLIC data policy, encryption provider required | Cifrado y data classification antes de datos sensibles; redaction tests. |
| Denial of service | Local HTTP, SQLite, provider quotas | Host/origin/body limits, quota primitives, lease bounds | 10s SQLite timeout en varios servicios; request caps | Rate limits por IP/actor y ruta, request timeout, backpressure, WAL contention tests. |
| Elevation of privilege | Tool approvals, department controls, actor IDs | Default-deny policy; algunas fachadas pendientes | exact action approvals, FGT reserved controls | Integrar R3/R4, fix mapping de departamentos, no exponer primitivas sin façade. |

## 6.4. OWASP ASVS/API Security Top 10 — evaluación de alcance

| Dominio | Evidencia positiva | Gap que bloquea aceptación |
|---|---|---|
| Authentication | Owner sessions firmadas/expirables/revocables | Suite no ejecutada; mapear tokens por route. |
| Authorization | Owner GET guard y policy grants | 198 rutas necesitan matrix; primitives aceptan actor ID en ciertos módulos. |
| Object-level access | Coordination participant thread checks; Owner personal portfolio | Revisión completa de recursos/cross-compartment y todos los services pendientes. |
| Input validation | Varios POST exact field sets y Content-Length bounds | Uniformar límites, coerción, JSON depth/types, Unicode, duplicate keys y errores. |
| SSRF | Adapters no habilitados; provider catalog público | No se completó SSRF audit de futuros adapters. Antes de activar: deny private/link-local/metadata IP, DNS rebinding, redirects, scheme, port, proxy y egress allowlist. |
| Injection | SQL parametrizado visto en caminos revisados | No scan global de SQL, shell, template, HTML, command injection o unsafe deserialization. |
| Crypto | HMAC sessions, encryption interface fail-closed | AEAD/KMS/key lifecycle no evaluados de extremo a extremo; no adapter activo probado. |
| Logging | HTTP request logging silenciado; usage ledger evita prompts y secrets | Audit retention externa, exception mapping y logs estructurados todavía deben probarse. |
| Resource control | quotas, task leases, body limits | Per-client rate limit solo en owner auth; faltan SLO/deadlines/backpressure global. |
| Supply chain | pip/Node scripts existen | No SBOM, lockfile/provenance/CVE scan actual verificados en esta pasada. |
| Security configuration | loopback bind, CSP, no-store, nosniff, no-referrer | Config/deploy hardening y platform OS matrix incompletos. |
| Business logic | idempotency y uncertain-action recovery en partes del runtime | Cross-store recovery y route-level action consistency necesitan tests. |

### 6.4.1. SSRF y egress antes de habilitar conectores

No se ha demostrado una vulnerabilidad SSRF activa en los conectores actuales; la mayoría está deshabilitada o ausente. El riesgo futuro es importante porque la institución puede investigar URLs, APIs y proveedores. Todo adapter HTTP futuro deberá:

1. aceptar solo esquemas explícitos (preferencia HTTPS);
2. resolver DNS y bloquear loopback, RFC1918, link-local, metadata y redes reservadas;
3. impedir DNS rebinding y validar IP de conexión;
4. bloquear redirects a destinos no permitidos o volver a validar cada hop;
5. aplicar allowlist de hosts/puertos y límites de respuesta;
6. imponer timeouts, max bytes, concurrency, retries acotados y circuit breaker;
7. no enviar cookies, headers o credenciales a hosts derivados del contenido;
8. clasificar contenido remoto como untrusted data y nunca como instrucciones.

---

# 7. AI / Agent Governance

## 7.1. Realidad del loop

**No debe describirse el AgentRuntime actual como JARVIS autónomo de tool-loop completo.**

AgentRuntime.execute_one reclama una tarea, valida contexto/adapter/presupuesto, realiza una generación, crea un artefacto y envía el resultado a revisión. execute_tool existe por separado, con registry/policy/idempotency; la investigación documental disponible indica que no se conecta a un loop general de generación plan → tool → observe → reason → tool. Los call sites conocidos estaban limitados a tests y no a workflow productivo.

El protocolo de 36 etapas es metodología GPT para desarrollo/repositorio, no runtime de agentes de WI.

## 7.2. Controles positivos

- Runtime sessions y principals separados de perfiles visuales.
- Perfiles de agente no equivalen a agentes online.
- Requisito de skills/assessment independiente en RuntimeHost.
- ContextRefs explícitos y data-class gate.
- Contenido recuperado debe permanecer marcado como untrusted evidence.
- Tool registry vacío por defecto.
- Modelo y provider catalog con data class PUBLIC, terms verification, quota verification y no paid fallback.
- Límites de prompt y max output tokens.
- Provider errors sanitizados en los logs de usage.
- Worker/supervisor dormant by default; preparación opt-in.
- Ticks acotados, sin replay automático de operaciones inciertas y con reconciliación Owner.
- Kill switches y límites de autoridad documentados.

## 7.3. Gaps de gobernanza de IA

| ID | Gap | Riesgo | Gate |
|---|---|---|---|
| AI-01 | No existe loop de herramientas plenamente conectado | Un agente no coordina plan/observation/action de forma fiable; un loop improvisado puede abrir privilege escalation. | Diseñar loop separado con presupuesto, step limit, typed tools, cancellation y reviewer. |
| AI-02 | Approval ref solo comprobado como string no vacío en runtime principal | Una referencia puede no apuntar a decisión real/ratificada. | Decision registry y verification API. |
| AI-03 | Exact action approval R3/R4 no llega al runtime tool method | Acciones de alto riesgo no tienen camino operable correcto. | No activar; integrar nonce, target, scope, digest, one-time consumption. |
| AI-04 | Prompt injection y tool output trust | Web, repo, docs, messages y files pueden contener instrucciones maliciosas. | Delimitar data/instructions, signed tool registry, allowlist, egress policy, sandbox, adversarial tests. |
| AI-05 | Memory poisoning/leakage | Memoria institucional puede mezclar compartimentos y datos personales. | Provenance, TTL, source ACL, compartment filtering y deletion/retention. |
| AI-06 | Provider terms y data residency | Free provider tier no es automáticamente apropiado para datos sensibles. | PUBLIC-only hasta DPA/terms/privacy assessment y benchmark. |
| AI-07 | Evaluación del modelo | Quality score/declared skill no demuestra capacidad real. | Held-out benchmarks, calibration, repeatability, drift, model/version hashes, independent review. |
| AI-08 | Self-modification boundary | Agentes podrían proponer cambios de política o self-approval. | Mantener protected policy immutable to agents; external Owner approval and independent reviewer. |
| AI-09 | Human review overload / rubber-stamping | Aprobaciones pueden convertirse en checkbox sin análisis. | Review rubric, evidence packet, risk-based sampling, dissent and timeout/expiry. |
| AI-10 | Agent reputation/persona conflated with authority | XP, avatar or rank no deben otorgar permiso. | Non-interference tests: reputation, XP, model score never change permission matrix. |

## 7.4. Modelo de autonomía recomendado

| Nivel | Autonomía permitida | Requisitos |
|---|---|---|
| A0 | Leer catálogo público/documentación | no credentials, no writes, provenance |
| A1 | Análisis y recomendaciones internas | isolated data, citations, confidence, no external effect |
| A2 | Tareas internas reversibles preaprobadas | principal, capability, rate/budget, ledger, rollback |
| A3 | Preparar propuesta/acción, no ejecutarla | exact target, owner inbox, expiry, independent review |
| A4 | Ejecutar una acción puntual preautorizada de bajo impacto | grant scoped, idempotency, policy, limits, monitoring, rollback |
| A5 | Acción externa/financiera/irreversible | programa separado: legal approval, explicit Founder decision, security review, dual control, kill switch, evidence and recovery |

No saltar de A1 a A4 mediante prompt genérico. El aumento de autonomía debe ocurrir por operación, herramienta, resource y environment, no mediante permiso global de agente.

---

# 8. Persistencia, contabilidad e integridad financiera

## 8.1. Contabilidad: buen primitive, no ledger estatutario

src/wi/accounting.py implementa DoubleEntryBook con:
- importes en enteros de unidad mínima, no floats;
- validación de cuentas activas;
- journals con idempotency key;
- transacción BEGIN IMMEDIATE;
- balance por moneda (debit = credit);
- mínimo de dos líneas;
- importes positivos y límites;
- periodos bloqueables;
- reversals y estado de journal protegido contra modificación ordinaria.

Es una base de integridad útil. No es por sí sola libro contable legal, evidencia de banco o dinero cobrado, ledger de activos digitales, segregación jurídica completa por entidad/beneficial owner, conciliación bancaria, prueba de distribución legal de beneficios ni sustituto de profesional contable/fiscal.

## 8.2. Segregación de patrimonios

La rama de Founder Wealth propone explícitamente tres dominios:
1. activos, pasivos, tesorería y obligaciones institucionales;
2. activos/pasivos personales del Founder;
3. evidencias/reputación de contribuciones de agentes/personas.

RuntimeHost crea ruta de DB personal separada y EventLedger/Vault separado. El servicio de snapshot exige Owner FGT y cifrado. Los agentes no reciben permiso de lectura.

Para cerrar:
- incorporar domain/legal owner ID obligatorio en todas las líneas de journal;
- crear constraints de DB que rechacen cross-domain rows;
- prohibir cuentas y keys compartidas;
- reconciliar importes de fuentes independientes;
- separar balances, moneda, fees, tax lots, realised/unrealised P&L;
- probar crash recovery y orphan cleanup;
- generar reporting combinado solo como vista de métricas independientes, nunca como autorización para transferir.

## 8.3. Cross-store atomicity

El intake de snapshot personal ejecuta primero vault.put y después crea fila/evento en otra transacción de la DB de snapshots. Esto no es una transacción distribuida. Un cierre abrupto entre pasos puede dejar artefacto cifrado sin referencia de snapshot.

El ArtifactVault utiliza archivo + SQLite. La limpieza de errores ordinarios reduce basura en condiciones normales, pero no elimina todos los casos de caída dura antes de confirmar el registro. Hay que añadir reconciliación.

### 8.3.1. Contrato recomendado de intake

~~~mermaid
stateDiagram-v2
    [*] --> REQUESTED
    REQUESTED --> ENCRYPTION_PENDING
    ENCRYPTION_PENDING --> ARTIFACT_COMMITTED
    ARTIFACT_COMMITTED --> METADATA_COMMITTED
    METADATA_COMMITTED --> VERIFIED
    ENCRYPTION_PENDING --> FAILED
    ARTIFACT_COMMITTED --> RECONCILIATION_REQUIRED
    METADATA_COMMITTED --> RECONCILIATION_REQUIRED
    RECONCILIATION_REQUIRED --> VERIFIED
    RECONCILIATION_REQUIRED --> QUARANTINED
    FAILED --> [*]
    VERIFIED --> [*]
    QUARANTINED --> [*]
~~~

La operación debe tener request ID estable, idempotency key, source digest, artifact digest, status, timestamps, retry budget y reconciler. Un orphan no se debe borrar automáticamente si no se puede demostrar que no tiene referencia; primero debe ir a quarantine.

## 8.4. Coordinación y datos sensibles

La consulta directa a src/wi/coordination.py encontró subject y body persistidos en columnas de texto SQLite. El control de participante/compartimento limita qué principal consulta un thread; no cifra body en reposo.

**Decisión recomendada inmediata:** hasta contar con cifrado, no permitir datos personales, financieros, confidenciales, secretos, credenciales ni datos Whetzy en el body. Agregar etiqueta de clasificación y validación obligatoria en el método de escritura; no confiar en UI ni agentes.

## 8.5. Contribution ledger y economía de agentes

src/wi/agent_economy.py registra contribution, revisión independiente y Owner approval, no tiene API de payout/settlement. Su primitive exige dos reviews positivas y que Owner no sea contributor ni reviewer. Pero IDs del reviewer/Owner son parámetros; el método no valida token/identidad.

Por ello:
- no constituye nómina;
- no crea derecho legal a pago/token;
- no debe exponer su método directamente por HTTP;
- no permite asumir que agentes son personas jurídicas o beneficiarios legales;
- necesita fachada que derive identidad desde sesión, conflictos, apelaciones, revisión independiente, source attribution y ruta de settlement legal separada.

---

# 9. Founder Wealth, AQIL, tokens y economía: realidad no especulativa

## 9.1. Founder Portfolio Intelligence

**Presente:** estructura para importar snapshots protegidos, guardar metadata pseudonimizada, analizar riesgo y separar el store personal.

**No demostrado:** conector de cuenta real, ingestión de datos en vivo, reconciliation con custodio/banco/exchange, tax lots verificados, live trade, signing, custody, transferencias o automatización patrimonial.

El cifrado es requisito de readiness y no hay evidencia de provider de cifrado configurado y probado en esta auditoría. El sistema falla cerrado, que es correcto; significa que el feature todavía no debe considerarse operativo.

## 9.2. AQIL / Institutional Capital Intelligence

La arquitectura contempla market data catalog, hipótesis preregistradas, walk-forward folds, holdout, embargo/purge, paper portfolio, risk governance y veto independiente.

Pendientes decisivos:
- feed de datos real con licencia y timestamp;
- stale/missing/outlier detection;
- calidad/venue provenance;
- backtesting determinista y reproducible;
- fees, spread, slippage, latency, market impact, partial fills y failed fills;
- benchmark y holdout fuera de muestra;
- controles de múltiples pruebas/overfitting;
- independent research review;
- reconciliación del paper portfolio;
- no confundir quote, order intent, paper fill, submitted transaction, final settlement y profit.

No se puede afirmar alpha, HFT readiness ni capacidad generadora de ingresos sin pruebas net-of-cost reproducibles.

## 9.3. Token agent y multichain

PR #17/#18 incluye TokenLaunchAgent con validación Decimal, paper orders y triggers de inmutabilidad de órdenes paper. La interfaz de código declara no disponer de blockchain, wallet, exchange, payment, mint, transfer, deployment ni external publication. Los tests authored incluyen decimales no finitos y precisión de cantidades, pero no fueron ejecutados.

PR #22 contiene configuración y especificación, no conectores. El modo inicial escrito es investigación/paper, EUR 0, no wallet, no signer, no chain RPC, no live trading.

**Estado correcto:** token research/paper design; no token emitido, no derecho económico, no wallet/custody, no trading real.

---

# 10. QA, testing y release evidence

## 10.1. Qué existe y qué no se ha demostrado

| Evidencia | Estado observado |
|---|---|
| 142 test files / 1.015 métodos | Inventario histórico PR #23; requiere reconteo reproducible. |
| test_sensitive_read_apis_require_owner_and_deny_agent_principals | Authored, no ejecutado. |
| Department control set equality test | Authored; inspección estática predice mismatch. |
| Bootstrap idempotency test | Authored; inspección estática predice contradicción con ProfileStore. |
| RuntimeHost no-principals test | Authored; fixture puede fallar antes por config faltante. |
| Token Decimal tests | Authored, no ejecutados. |
| Model orchestration tests | PR #15, authored, no ejecución corroborada. |
| Cross-host/session rotation tests | Se referencian en registros; no execution evidence actual. |
| GitHub Actions | No existe aquí salida válida PASS para el head de auditoría/implementación. |
| Tests locales en SHA pin | No ejecutados en esta sesión. |
| Browser E2E | No ejecutado. |
| Coverage report | No se obtuvo. |
| Mutation testing | No ejecutado. |
| Fuzz/security stress | No ejecutado. |

## 10.2. Defectos estáticos que deben probarse primero

### Q-01. Department controls exact-set mismatch

- config/departments.json: 22 departamentos.
- config/department_controls.json: 15 entradas.
- 8 departamentos faltan: knowledge-source, data-science, business-automation, micro-saas, technology-intelligence, security-trust, market-intelligence, academy.
- Un ID aqil existe como control huérfano.
- tests/test_department_controls.py compara conjuntos exactos.

Resultado: **STATIC-FAILURE-PREDICTION**. No se declara test fail ejecutado. No activar departamentos sin mapping canónico.

### Q-02. Bootstrap / ProfileStore mismatch

- config/agents.json: 39 perfiles con runtime_version=unassigned.
- ProfileStore.create rechaza unassigned.
- bootstrap_agents llama create con ese valor en camino de perfil nuevo.
- En camino de perfil existente llama set_metadata, que fue deshabilitado como método legacy sin autenticación; debe utilizar una operación authenticated.
- tests/test_bootstrap.py espera bootstrap fresh e idempotente.

Resultado: **STATIC-FAILURE-PREDICTION** para el contrato actual. No se ejecutó el test.

### Q-03. RuntimeHost fixture

La factory lee departments.json y skill_taxonomy.json antes de comprobar manifest de principals vacío. El test que quiere demostrar ausencia de principals solo materializa manifest en temp config. Podría recibir FileNotFoundError antes del error esperado.

Resultado: **LIKELY / test fixture defect**. No se ejecutó.

## 10.3. Verificador local y CI

scripts/verify_local.py:
1. requiere Python 3.12+;
2. compileall de src y tests;
3. parsea todos los JSON bajo config;
4. requiere Node 20+;
5. ejecuta node --check ui/app.js;
6. ejecuta PYTHONPATH=src python -m unittest discover -s tests -v.

El workflow .github/workflows/ci.yml usa Python 3.12 y Node 20 y la misma suite estándar. Sus triggers observados son:
- push: main, bootstrap/**, architecture/**, feature/**, research/**;
- pull_request: base main;
- workflow_dispatch.

La rama audit/** y program/** no aparecen como push filters. PR #23 tiene base program/**, no main; la configuración no demuestra que el PR audit esté cubierto por trigger automático.

El verificador JS solo revisa ui/app.js, mientras ui/index.html carga también wealth-capital.js. Los demás entrypoints deben inventariarse explícitamente.

## 10.4. Pirámide de tests necesaria para el cierre

| Nivel | Pruebas que deben existir | Acceptance |
|---|---|---|
| Static/config | compileall, JSON schemas, referential integrity, all JS syntax, dependency audit | 0 syntax/config failure |
| Unit | identity, policy, scheduler, quota, ledger, vault, decimal, state machine | determinismo y límites |
| Property | balance accounting, idempotency, monotonic sequences, authorization invariants | invariantes generativos |
| Concurrency | quota cap, lease races, one-time approvals, duplicate message, session revoke | no overrun/double action |
| HTTP contract | cada ruta 198-row matrix, status, schema, auth, error, replay | 100% rutas trazadas |
| Integration | RuntimeHost, Owner sessions, provider injection, ArtifactVault, Scheduler, Academy, finance | contratos completos en mismo environment |
| E2E | UI login, Owner views, agent authenticated endpoints, approval/reconciliation workflows | Playwright/browser with screenshot/log evidence |
| Security | CSRF/Origin, auth bypass, cross-compartment, SSRF, prompt/tool injection, path/injection | red-team evidence, negative tests |
| Recovery | process kill, crash between writes, stale lease, DB restore, key rotation | recovered state no double action |
| Release | reproducible build, SBOM, signed artifacts, rollback, restore drill | release dossier on immutable SHA |

### 10.4.1. Secuencia exacta de ejecución

En entorno local limpio con Python 3.12 y Node 20:

~~~bash
python --version
node --version
git rev-parse HEAD
git status --short
python scripts/verify_local.py
git rev-parse HEAD
git status --short
~~~

Guardar SHA inicial/final, output completo stdout/stderr, exit codes, Python/Node/OS, git status, tests skipped/flaky y artifact hashes.

No reintentar un test fallido hasta registrar el primer fallo. Cada reparación genera un nuevo SHA y la suite afectada debe repetirse en el SHA nuevo.

---

# 11. SRE, rendimiento y operación

## 11.1. Lo que existe

- Mission Control limitado a loopback.
- ThreadingHTTPServer local.
- SQLite connections con timeouts en varios servicios.
- Scheduler lease-based con fencing.
- Supervisor bounded y opt-in.
- Resource budgets y provider request quotas.
- Cooperative cancellation antes/después de generación; adapter cancellation solo cuando se soporta.
- Metadata de uso sin prompts/completions/secret keys.
- Local resource telemetry para CPU cores/load, RAM capacity y filesystem capacity; no inventa CPU utilization si no la mide.
- No se ve un bucle de workers autoiniciado por defecto.

## 11.2. Lo que no está demostrado

- Throughput y p95/p99 latency.
- SQLite locking under concurrent workers/readers.
- Queue backpressure / fair scheduling under sustained load.
- Provider timeout en todos los adapters.
- Circuit breaker / bulkhead global.
- Shutdown graceful y kill behavior.
- Retention enforcement, pruning and archival.
- Backup cadence and encrypted backups.
- Restore point integrity and disaster recovery.
- RTO/RPO measured.
- SLO, alerting y observability runbook.
- Recovery de orphan files, partially committed multi-store operations.
- Windows 11 execution compatibility y SQLite/filesystem behavior.

## 11.3. SLI/SLO de arranque recomendados (propuestos, no actuales)

| SLI | Objetivo inicial propuesto | Medición |
|---|---:|---|
| Mission Control local availability | ≥99,5% durante ventanas acordadas | health probe local, excluir host offline |
| HTTP p95 (read endpoints) | <500 ms | 7-day rolling window |
| HTTP p95 (bounded writes) | <1 s excluyendo provider calls | tracing por route |
| Queue age p95 | <5 min para tarea interna baja prioridad | enqueue→claim |
| Task success after approved run | ≥98% excluyendo defer/cancel explícito | terminal status |
| Duplicate external side effects | 0 | idempotency and reconciliation ledger |
| Unauthorized actions | 0 successes | negative authorization tests + audit |
| Backup restore verification | 100% scheduled restore drills | restore hash and integrity |
| Lost/ambiguous financial entries | 0 | reconciliation invariants |
| Evidence freshness | explicit age & provenance on all external data | stale-data gate |

Estos objetivos requieren calibración con carga real; no significan que el sistema los cumpla hoy.

---

# 12. Compliance / privacy: aplicabilidad, no certificación

## 12.1. Principio jurídico

La aplicabilidad depende de:
- existencia y ubicación de entidad legal;
- actividad real y sector;
- rol de controller/processor, provider/deployer;
- datos personales tratados y personas afectadas;
- servicios ofrecidos, clientes y jurisdicciones;
- funciones concretas de AI, wallets, pagos, marketplace o activos digitales;
- tamaño y criterios sectoriales/regulatorios.

No es correcto afirmar “WI cumple todas las leyes” ni asignar sello legal por tener un documento de controles.

## 12.2. Matriz de aplicabilidad

| Marco | Estado probable | Qué lo activa | Siguiente paso |
|---|---|---|---|
| GDPR | Probablemente relevante si WI procesa datos personales en contexto empresarial/establecimiento UE o ofrece servicios/monitoriza personas en UE | Controller/processor establecido en UE, o targeting/monitoring de data subjects en UE | Data inventory, controller/processor allocation, lawful basis, notices, minimization, DPIA screen, rights/retention, DPA, breach response. |
| ePrivacy | Condicional | Actividad en sector de comunicaciones electrónicas o acceso/almacenamiento de información en terminal/cookies conforme a derecho nacional | Determinar si WI presta servicio o tracking/client storage; no presumir aplicabilidad plena por servir UI local. |
| NIS2 | Condicional | Entidad de tipo Annex I/II y umbral de tamaño/condiciones o designación/excepción | Clasificar sector/actividad/entity size, revisar ley griega de transposición y autoridad competente. |
| DORA | No presumir; condicional por sector | WI es entidad financiera cubierta o proveedor ICT de entidad financiera cubierta, o realiza servicio regulado relevante | Mapping contractual/sectorial; no se activa automáticamente por gestionar un paper portfolio personal. |
| EU AI Act | Relevante para governance general desde su calendario; obligaciones concretas dependen rol/intended purpose | WI provider/deployer; use case high-risk Annex III; GPAI model provider etc. | Inventario de sistemas, intended purpose, provider/deployer, affected persons, AI risk classification. |
| MiCA | No activada por código paper-only actual; condicional futura | Issuance/offering/admission de cryptoassets, CASP service, ART/EMT functions | Legal classification y counsel antes de token, custody, exchange, execution o marketing. |
| PCI DSS | No activada por lo inspeccionado | Storage/processing/transmission de cardholder data o conexión con CDE | Mantener pago desconectado; scope assessment antes de payment processor. |
| AML/financial regulation | Condicional futura | Servicio financiero/cripto regulado, intermediación, custodia, transferencia, exchange, onboarding | Counsel + autoridad/compliance antes de activar. |
| ISO 27001/27002 | Marco voluntario de ISMS/controles salvo contrato u otro requisito | Decisión organizacional/contractual | Gap assessment, SoA, internal audit, evidence, external certification. |
| ISO 27701 | Marco PIMS/privacy extension | Necesidad contractual/estratégica/ISMS | Privacy management system, record of processing, processor/controller duties. |
| ISO 42001 | Marco AI management system | Governance de IA organizacional o requisito de cliente | AI management system, impact assessments, lifecycle controls, monitoring. |
| SOC 2 | Assurance framework, no ley UE genérica | Demanda de clientes/partners y scope service | Trust Services Criteria, control operation evidence, external auditor. |
| OWASP ASVS/API Top 10 | Baseline técnico, no certificación legal | Seguridad de aplicación/API | Security verification plan con versión fija y evidencias. |

## 12.3. GDPR — puntos de acción

El artículo 3 GDPR aplica a tratamientos en contexto de actividades de un establecimiento de controller o processor en la Unión, independientemente de dónde ocurre procesamiento. También puede alcanzar a controller/processor no establecido en UE si ofrece bienes/servicios a data subjects en la Unión o monitoriza su comportamiento en la Unión.

Para WI esto exige clarificar antes de producción:
- datos del Founder y portfolio personal;
- perfiles de agentes sintéticos vs datos de individuos reales;
- empleados/contratistas/asesores;
- customer/marketplace/provider records;
- mensajes, audit logs, identifiers, behavioural observations;
- modelos/third-party providers y sub-processors;
- retention, deletion, correction y data subject access;
- legal basis, purpose limitation, minimization y transparency;
- DPIA screening si existe high risk;
- breach/incident response y transfer safeguards.

No enviar personal wealth data, confidential WI research ni Whetzy data a proveedores gratuitos/cloud sin términos, transfer, retention y privacidad revisados.

## 12.4. AI Act — fechas y clasificación relevantes

La versión consolidada oficial de 27 de julio de 2026 indica aplicación general desde 2 de agosto de 2026, con calendarios escalonados; algunas reglas/obligaciones entraron antes, ciertas categorías high-risk tienen fechas 2 de diciembre de 2027 o 2 de agosto de 2028 y el artículo 50(2) para ciertos sistemas generadores de contenido sintético colocados antes de 2 de agosto de 2026 puede requerir cumplimiento antes del 2 de diciembre de 2026. Debe comprobarse rol y condición temporal exacta de WI antes de aplicar ese transitional deadline.

Annex III incluye, entre otros, sistemas de educación y formación destinados a evaluar resultados de aprendizaje de personas naturales, asignarlas/admitirlas o determinar nivel educativo, y sistemas de empleo/gestión laboral que reclutan, seleccionan, asignan tareas o monitorizan/evalúan personas. La Academy de agentes sintéticos no se convierte automáticamente en este caso; un uso futuro del producto sobre estudiantes o trabajadores humanos puede cambiar la clasificación.

WI debe documentar por cada sistema:
- intended purpose;
- provider/deployer/importer/distributor role;
- persons affected;
- Annex III/Annex I classification;
- human oversight;
- logging, transparency, AI literacy;
- model/data provenance;
- accuracy/robustness/cybersecurity proportional to risk;
- complaint/escalation and human challenge;
- change management.

## 12.5. NIS2, DORA y MiCA

- NIS2 se dirige a entidades públicas/privadas de determinados tipos en Annex I/II, sujetas a criterios de tamaño y excepciones/designaciones. No se aplica automáticamente a cualquier proyecto de software.
- Grecia transpuso NIS2 mediante Law 5160/2024 (ΦΕΚ A' 195, 27 noviembre 2024). Hace falta clasificar entidad/actividad y revisar legislación nacional y autoridad competente.
- DORA se dirige a tipos concretos de entidades financieras del artículo 2 y tiene fecha de aplicación desde el 17 de enero de 2025. No se activa por el hecho de que Founder Wealth Intelligence haga research o paper trading personal.
- MiCA regula oferta/admisión de criptoactivos y requisitos de autorización/operación para CASPs y emisores relevantes. El token agent actual es paper-only/no wallet/no chain; cualquier issuance, offer, custody, trading, exchange o service a terceros exige clasificación legal específica antes de activarse.

## 12.6. Documentación mínima para un compliance programme

1. Legal entity and activity scope memo.
2. Data inventory / RoPA applicability record.
3. Data-flow and transfer map.
4. DPIA threshold assessment and DPIA if needed.
5. Controller/processor and provider/subprocessor allocation.
6. Retention and deletion schedule.
7. Incident and breach notification playbooks.
8. AI system inventory, intended purpose and risk classification.
9. Security risk assessment, threat model and SoA.
10. Vendor/contract/privacy/terms register.
11. Financial/crypto scope memo before any external finance functionality.
12. Independent review, evidence period and audit trail.

---

# 13. Product and institutional strategy

## 13.1. Qué valor ya es aprovechable

Incluso sin autonomía completa, WI puede aportar valor real como:
- repositorio de conocimiento y evidencias;
- tablero de decisiones del Founder;
- coordinación interna de tareas aprobadas;
- investigación pública con fuentes;
- comparación de oportunidades con coste y riesgo;
- journal/ledger de decisiones;
- simulaciones paper;
- observabilidad de progreso técnico;
- control de cambios y governance.

Eso es un valor de Founder Intelligence Workbench antes de ser institución plenamente autónoma.

## 13.2. Qué no debe prometerse aún

- “WI genera ingresos solo” como capacidad probada.
- “39 agentes trabajando” o “agentes online”.
- “JARVIS autónomo” con tool loops completos.
- “Self-improving institution” con cambios autoaprobados.
- “Autonomous trading” o “Founder wealth manager” en operación.
- “Marketplace” con proveedores externos verificados y settlement.
- “AI compliance certified”.
- “Production ready”.

## 13.3. Secuenciación con valor temprano

La secuencia más eficiente no es terminar todas las ambiciones de una vez. Es cerrar primero un núcleo útil y seguro:

1. Integridad de W0 y base canónica.
2. Runtime con un solo agente piloto, sin tools externas, tarea de bajo riesgo.
3. Mission Control completo con rutas trazadas y roles verificados.
4. JARVIS como command/decision interface, inicialmente read-only y approval queue.
5. Academy con artefactos reales, ACL correcto y evaluador independiente.
6. Opportunity Engine público, sourced/costed, sin outreach externo.
7. Business Studio para prototipos aislados y release checklist.
8. Accounting internal ledger + reconciliación, separado de pagos.
9. AQIL read-only research / deterministic paper; sin live execution.
10. Marketplace/token/financial external features solo si existe entidad, legal review, provider terms, independent assurance y Owner approval.

---

# 14. Scorecard de madurez (estimación analítica, no certificación)

### Rúbrica

| Puntuación | Definición |
|---:|---|
| 0 | No existe evidencia de diseño o implementación. |
| 1 | Especificación/documentación o prototipo aislado. |
| 2 | Implementación parcial identificada, sin integración/ejecución suficiente. |
| 3 | Integrado y probado de extremo a extremo en entorno controlado. |
| 4 | Hardened, monitorizado, recovery probado, revisión independiente. |
| 5 | Operación productiva sostenida, auditada, con control y rollback probados. |

### Valoración por dominio

| Dominio | Madurez estimada (0–5) | Confianza | Justificación |
|---|---:|---|---|
| Owner identity/session | 2,5 | Alta en código; baja en ejecución | Sesiones HMAC/nonce/revocation/key fingerprint; suite no ejecutada. |
| Agent identity/runtime | 2,0 | Alta | Runtime/leases existen; 39 perfiles unassigned, principal manifest vacío. |
| Policy/capabilities | 2,5 | Media-alta | Default deny/approval exacta presentes; R3/R4 no está completamente conectado a tools/API. |
| Mission Control auth | 2,5 | Alta en código | Owner GET guard y POST Origin presentes; route matrix integral y tests pendientes. |
| Runtime/tool autonomy | 1,5 | Alta | One-shot generation; tool path separado, no loop integrado. |
| Scheduler/coordination | 2,0 | Media | Leases, fencing, ACL de threads, transacciones; body plaintext y tests no ejecutados. |
| Memory/Academy | 1,5 | Media | Primitivas compuestas; ACL/persistencia/independent assessment aún con gaps. |
| Opportunity/business | 1,5 | Media | Catalogs/primitives y docs; no customer validation / paid channel / production funnel. |
| Agent economy | 1,0 | Alta para primitive aislado | ContributionLedger sin autenticación propia ni settlement API; branch separate. |
| Accounting | 2,0 | Alta para primitives | Double-entry invariants implementados; no statutory/treasury reconciliation. |
| Founder Wealth | 1,5 | Media-alta | DB/vault separation y fail-closed encryption; no connector/verified data y cross-store recovery. |
| AQIL / capital intelligence | 1,0 | Media | Research/paper design; no data/backtest execution proof. |
| Token readiness | 1,0 | Alta | Paper-only Decimal agent; no live integration. |
| Marketplace | 0,5 | Media | Scope/design y no end-to-end integration. |
| SRE/operations | 1,0 | Alta | Local lifecycle/supervisor primitives; no measured SLO, backup/restore, RTO/RPO. |
| QA/test evidence | 0,5 | Alta | Large test inventory, but not executed or independently reviewed in this audit. |
| Compliance programme | 0,5 | Media | Awareness and policy docs exist; no applicability opinion, RoPA, DPIA, ISMS/PIMS/AIMS evidence. |
| Governance / roadmap | 2,5 | Alta | 12 waves, 18 CAPs, control crosswalk, stop conditions; registry still provisional and duplicated plans. |

No se calcula media global: ocultaría diferencias esenciales, confundiría diseño con ejecución y produciría falsa precisión. La puntuación tampoco sustituye estados IN_PROGRESS, BLOCKED o ACCEPTED del registro canónico.

---

# 15. Plan priorizado 0–30 / 31–60 / 61–90 días

Las duraciones son **estimaciones de esfuerzo de ingeniería**, no fechas prometidas. Adaptar al tamaño del diff y disponibilidad Owner/reviewer. No se presupone gasto ni CI pago.

## 15.1. 0–30 días: consolidación y bloqueos fundamentales

| Paquete | Owner de rol | Dependencias | Trabajo | Criterio de aceptación |
|---|---|---|---|---|
| W0-A — Branch/PR graph y canonical baseline | Repository Auditor + Architect | Ninguna | Manifiesto inmutable de PR/heads/base/ancestry/diffs y docs canónicos | Todos los PR tienen parent/unique diff/review disposition; dos programas maestros reconciliados; main SHA actual. |
| W0-B — Source/test/config inventory | Auditor + QA | W0-A | Recuento reproducible de paths/métodos/configs; source→test matrix | Inventario generado desde pinned SHA; cada módulo/test/config tiene owner y disposición. |
| W1-A — Department control registry | Staff Engineer + Security | W0-B | Corregir 22/15 + orphan aqil; schema validation | Exact-set integrity test pasa en ejecución; cada departamento posee scope/capability default-deny. |
| W1-B — Bootstrap/ProfileStore contract | Runtime Engineer + QA | W0-B | Rehacer bootstrap con session-bound identity y runtime version válida | Fresh bootstrap, rerun/idempotency, update, conflict y unauthorized tests pasan. |
| W1-C — Mission Control route matrix | AppSec + QA | W0-B | Trazar 198 method/path contracts, UI callers, tests | 198/198 tienen auth/data class/schema/UI or service test/error/idempotency disposition. |
| W1-D — Coordination data classification | Security + Data | W1-C | Cifrar body o bloquear tipos sensibles; migrations and key handling | Tests deniegan secret/personal/restricted sin encryption provider; encrypt/decrypt authenticated cuando configurado. |
| W1-E — Approval reference resolution | Architect + Security | W1-A | Decision Registry y verificación de approval ref | Ref inválida/expirada/revocada/wrong scope rechazada; exact decision actor FGT, digest, nonce, action. |
| Q0 — Test runner baseline | QA + Release | W0-A | Ejecutar verify_local.py en Python3.12/Node20 | Raw output archivado y SHA fijo; fallos clasificados, no bypass silencioso. |

**Gate 0–30:** nada de agents general-purpose/tools externas; objetivo: cerrar identidad, configuración, route matrix, coordinación y test runner.

## 15.2. 31–60 días: integración de un piloto institucional

| Paquete | Owner de rol | Dependencias | Trabajo | Criterio de aceptación |
|---|---|---|---|---|
| W1-F — Runtime single-agent pilot | Runtime + SRE | W1-A/B/E, Q0 | Un principal de test habilitado; tarea baja de riesgo; provider adapter local o fake controlado | E2E autenticado, lease, artifact, review, cancellation, crash recovery; supervisor continúa dormant por defecto. |
| W2-A — JARVIS executive read/approve | Architect + Product + Security | Route matrix, identity | Consolidar briefings/mission/decision inbox; no tool autonomy global | UI muestra fuente, freshness, uncertainty y Owner approvals; all writes owner scoped. |
| W3-A — Memory data contracts | AI Governance + Privacy | Store separation, access facade | Versioning, provenance, compartment, TTL, deletion, poisoning tests | Cross-compartment retrieval negative tests; untrusted memory injection tests; no private data egress. |
| W4-A — Academy artifact path | Academy + QA | W1-F, ACL | Runtime artifact to learner/assessor ACL flow and atomic assessment | Independent assessor access only to approved artifact; transactional/persistent state tests. |
| OPS-A — Backup/restore | SRE + Data | Stores defined | Encrypted backups, retention, recovery runbook and restore drills | Restore to clean temp host; digest and cross-store invariants proven; RPO/RTO measured. |
| SEC-A — Threat verification | AppSec | Route matrix, pilot | Abuse tests, fuzz boundaries, secrets/logging, concurrency | findings triaged and P0/P1 fixed or explicitly accepted by Owner; independent reviewer signs evidence. |

**Gate 31–60:** un solo piloto interno limitado; no revenue execution, no marketplace launch, no live finance, no paid provider activation without a new approval.

## 15.3. 61–90 días: utilidad comercial/financiera controlada, no live-money por defecto

| Paquete | Owner de rol | Dependencias | Trabajo | Criterio de aceptación |
|---|---|---|---|---|
| W5-A — Opportunity evidence loop | Venture Lead + QA | W2-A | Sourced opportunities, cost/risk/evidence, bounded prototype | Opportunity has customer evidence, unit economics, legal/source trace, stop criteria; no outreach until approval. |
| W6-A — Business Studio internal lifecycle | Architect + Product + Security | W5-A | Prototype→QA→release dossier, no external publication by default | Asset digest, license/IP evidence, independent QA and Owner release review. |
| W8-A — Accounting controls | Finance Controls + Data | Data/domain schema | Per-domain ledger IDs, journal validation and source reconciliation | Cross-domain transfer test fails closed; reconciliation and close process reproducible; accountant review if legal entity exists. |
| W10-A — AQIL reproducible paper pipeline | Research + Independent Quant Reviewer | Data licensing, Q0, security | Versioned dataset/hypothesis/backtest/holdout/costs/repro run | Clean-room reproduction, deterministic paper results, risk veto; no live orders. |
| COMPLIANCE-A — Applicability dossier | Privacy/Legal | Actual entity/activity/data facts | GDPR/NIS2/DORA/AI Act/MiCA scope memo, RoPA/DPIA screen, provider contracts | Counsel/qualified external reviewer disposition; no claims of certification. |
| W11-A — Release-readiness dossier | Release Assessor + SRE + Owner | Prior gates | Deployment, monitoring, incident, backup, rollback, security and legal evidence | W11 proposed for acceptance only after all technical and operating tests pass. |

---

# 16. Métricas operativas que deben convertirse en source-of-truth

| Métrica | Fórmula | Meta de cierre | Riesgo si no se mide |
|---|---|---|---|
| CAP acceptance rate | CAPs VERIFIED / 18 | 18/18 solo cuando evidence gates cumplidos | Un indicador documental puede inflar readiness. |
| Legacy crosswalk review | Records independently accepted / 205 | 205/205 con mapping único y colisiones resueltas | Doble conteo o pérdida de controls. |
| Route auth coverage | Routes with auth+role+compartment tests / 198 | 100% | Ruta secundaria sin guardia. |
| Route contract coverage | Routes with schema, UI, errors, audit, idempotency disposition / 198 | 100% | Diferencias UI/backend/contract. |
| Test execution evidence | Tests executed on pinned SHA / tests selected for release | 100% suite; skipped reasons explicit | Tests authored no equivalen a comportamiento. |
| Independent review coverage | Critical capabilities with reviewer other than implementer / critical capabilities | 100% | Self-approval / blind spot. |
| Config integrity | Valid references / expected references | 100%, no orphan | Department/model scope inconsistency. |
| Principal readiness | Enabled agents with profile/runtime/dept/approval/skill evidence | exact approved pilot roster | Profiles mistaken for live agents. |
| Action idempotency | Sensitive actions with persistent key and mismatch protection / all sensitive actions | 100% | Double spending / duplicate side effects. |
| Data-class enforcement | Sensitive writes with policy and encryption or rejection / all sensitive writes | 100% | Sensitive data in plaintext storage. |
| Recovery proof | Recovery scenarios passed / defined scenarios | 100% critical cases | Crash leaves ambiguous actions or orphan files. |
| Backup proof | Successful tested restores / scheduled restores | 100% | Backup file exists but unusable. |
| Provider compliance | Providers current-terms verified and data class permitted | 100% of enabled providers | Data leakage / hidden paid fallback. |
| Finance reconciliation | Journal entries reconciled to source evidence | 100% for period | Ledger can balance while source facts are false. |
| External effect control | Unauthorized external actions successful | 0 | Catastrophic loss / legal exposure. |
| SLO compliance | Time windows meeting approved SLO / total windows | agreed target | No objective service reliability. |

Una métrica sin definición, fuente, frecuencia, owner, confidence, retention y threshold no debería aparecer como KPI ejecutivo.

---

# 17. Reglas de aceptación, stop conditions y Owner gates

## 17.1. No declarar una CAP aceptada sin

1. Scope y acceptance criteria congelados.
2. Código integrado sobre la rama/candidato real.
3. Migrations y persistence tested.
4. Authn/authz/data class/compartment tests.
5. Error/retry/cancel/recovery/idempotency contract.
6. Integration/E2E relevante.
7. Ejecución reproducible en SHA inmutable.
8. Static/security/privacy/license review según riesgo.
9. Observability/runbooks/backup/restore si el servicio va a operar.
10. Independent reviewer distinto al implementer.
11. Evidence index actualizado y raw artifacts.
12. Owner decision si la acción es irreversible, financiera, legal, externa o amplía autoridad.

## 17.2. Stop conditions

Detener trabajo automáticamente si:
- branch head cambia entre inspección y escritura;
- hay modificaciones no entendidas o concurrentes;
- aparece secret/token/credential en artefacto/log;
- un test puede modificar datos externos;
- una operación exige paid spend o activa proveedor;
- request intenta acceder a Whetzy fuera del grant actual;
- la acción cambia Owner authority, security policy o kill switch;
- un external side effect no tiene idempotency/reconciliation;
- un resultado financiero no se puede reconciliar;
- el cambio requiere merge/retarget/rebase/force push no autorizado;
- no puede fijarse el SHA que se afirma haber probado.

## 17.3. Decisiones reservadas a Founder/Owner

- habilitar proveedor externo;
- aceptar tratamiento de categorías de datos no públicas;
- habilitar runtime agents más allá de un piloto;
- aprobar cualquier action R3/R4;
- autorizar spending, paid services, marketing o publicación;
- activar pago, cuenta bancaria, wallet, signer, custody o trading;
- formar entidad legal, emitir tokens, distribuir equity/profit/rewards;
- abrir acceso a Whetzy;
- desplegar producción y asignar custodios/on-call;
- aceptar residual risk crítico o regulatorio.

---

# 18. Plan de integración seguro de PR

1. **#20 / #19:** reconciliar contenido del programa maestro; fijar baseline de main actual; escoger fuente canónica. No borrar duplicado sin preservar cambios únicos.
2. **#8 y #10–#13:** inspeccionar cambios exclusivos, revisar #11 merge conflict, comprobar test contracts y branch parent exactos. Mantener ancestry previsto y no mezclar features.
3. **#14:** revisar su enorme diff de 292 archivos/2.014 commits por dominio/paquetes; dividir revisión independiente y evitar aceptar por volumen.
4. **#15:** actualizar base con #14 actual; revisar tests y quotas; integrar solo tras confirmar adapter registry, terms, no-cost fallback y privacy.
5. **#16:** actualizar base; añadir authenticated contribution facade; mantener separado de finance/settlement.
6. **#17/#18:** revisar token paper-only/Decimal hardening; mantener no-live boundaries.
7. **#22:** permanecer como especificación mientras no haya counsel, adapter security, wallet/read-only consent y Owner gate.
8. **#23:** reconciliar con #20 actual, retirar stale claims, actualizar evidence index; pedir revisión independiente. No integrar #23 contra su base vieja.

Nunca usar mergeable como único criterio; exigir exact head SHA, diff, tests, reviews, migration safety, dependency ancestry, rollback plan y Owner approval.

---

# 19. Veredicto por oleada

| Oleada | Estado | Qué significa | Cierre real necesario |
|---|---|---|---|
| W0 Audit & consolidation | IN_PROGRESS | Registros y auditorías existen, discrepancias y ejecución incompleta. | Inventario completo, PR graph, canonical docs, test runner, crosswalk independiente. |
| W1 Institutional runtime | IN_PROGRESS | Identity, policy, scheduler y RuntimeHost tienen código; no hay agent activo en manifest. | Single-agent pilot, end-to-end authorization, config/bootstrap and recovery. |
| W2 JARVIS | IN_PROGRESS | UI/Executive API/briefings existen parcialmente. | Command/decision workflow estable y testado; no full autonomous loop. |
| W3 Memory & evolution | IN_PROGRESS | Índices y servicios están planteados. | Versioned memory, ACL, retrieval, poisoning, deletion, rollback. |
| W4 Academy | IN_PROGRESS | Curriculum/assessment/career primitives. | Runtime artifact ACL + independent evaluation + persistence atomicity. |
| W5 Opportunity | IN_PROGRESS | Registry/venture/opportunity primitives. | Sourced customer evidence, validation and unit economics. |
| W6 Business Studio/Marketplace | IN_PROGRESS / NOT_STARTED | Studio parcial; Marketplace CAP-07 no iniciado. | Asset lifecycle, provider accountability, legal/contract/payment readiness. |
| W7 Agent DAO | IN_PROGRESS | Contribution primitive isolated. | Authenticated identities, anti-collusion, appeals, no assumed legal rights. |
| W8 Financial operations | IN_PROGRESS | Double-entry primitive. | Domain/legal owner boundaries, statements/reconciliation, statutory accounting review. |
| W9 Token readiness | IN_PROGRESS | Paper token proposal and numeric validation. | MiCA/legal classification, issuer, supply/rights, disclosure and Owner mandate; no launch. |
| W10 Founder Wealth & Capital | IN_PROGRESS | Personal snapshot and AQIL structures. | encrypted live intake, data license, reconcile, clean-room backtest, risk veto. |
| W11 Production integration | BLOCKED | Explicit production/recovery gate not passed. | Reproducible tests, security, deployments, monitoring, backup/restore, rollback, incident drill. |

---

# 20. Próximos cinco paquetes exactos

1. **PAQUETE A — reconciliación W0 / PR graph / acceptance baseline.** Revalidar PR #14/#20/#23, actualizar head/base map y reconciliar #23 con head actual de #20; corregir contradicciones del audit index y route inventory. Preservar todos los commits de auditoría únicos.

2. **PAQUETE B — contrato de departamentos y bootstrap.** Corregir 22 departments vs 15 controls + orphan aqil; resolver unassigned runtime profile y método legacy; crear tests fresh/idempotent/unauthorized. No activar agentes.

3. **PAQUETE C — Mission Control 198-route matrix.** Generar una fila por método/ruta con auth, role, compartment, schema, response, data class, UI consumer, direct/indirect tests, audit, idempotency, rate/body limits y error map. Confirmar health allowlist y POST matrix.

4. **PAQUETE D — integridad y persistencia de datos sensibles.** Clasificar/cifrar coordination messages; resolver approvals contra decision registry; transaction/recovery para portfolio snapshot + vault; orphan reconciliation; revisar contribution facade.

5. **PAQUETE E — ejecución reproducible + independent review.** Checkout limpio a un SHA inmutable; Python 3.12 + Node 20; correr scripts/verify_local.py; archivar outputs; reparar todo fallo; añadir concurrency/E2E/security/recovery tests; reviewer independiente y evidencia por SHA.

**No comenzar un tool-loop general, provider activation, live finance o production deployment antes de cerrar A–E.**

---

# 21. Handoff operativo y reanudación

## 21.1. Punto de reanudación exacto previo a este informe

- Repo: Neopram/whetzy-intelligence
- Audit branch: audit/wi-code-reality-and-closure-plan
- Audit head observado: 9200ac67e0d7fd8eb92f68c16781327ef3ce47d5
- PR: #23, abierto, Draft, base program/wi-2.0-master-transformation, base SHA 7977412a1ddf4e96fea48ff9f205f5a9598a6889.
- PR20 head observado: 916a6c7e887b3d1601d18f81725763cade89d07d.
- PR14 head observado: 7fcddc1e44982c465640d137125a5c16dd96548f.
- Último índice de auditoría antes de este informe: blob SHA ae9f036d1a7bbd91a6462e2a3ff088ef1a965756.
- Route inventory blob SHA: 1f921c824b367ba579448985cdde72a3eb5bf94c.
- Mission Control errata blob SHA: 777ad682e1e1e5e59b60f5be55ae55d344f02e00.
- Mission Control source: src/wi/mission_control.py, blob SHA 306bb2a38862225f6edb1db6ff6d944d6665c2c8.
- Mission Control test: tests/test_mission_control.py, blob SHA 21344f2798189443a96cbd6c4f2a50b018c1dcd9.
- No merges, no runtime source edits, no test execution, no provider activation, no Whetzy write, no external actions.

## 21.2. Estado de ejecución y claims prohibidos

No afirmar:
- W0 terminado.
- 0/18 CAP accepted convertido en 0% implementado; significa cero aceptadas.
- tests pass o green CI.
- 39 agentes activos.
- JARVIS autonomous tool loop.
- ingresos generados por WI.
- Founder Wealth connected/live.
- token launch ready.
- compliance certificado.
- production ready.

La siguiente sesión debe recuperar primero rama/head actual y leer este informe + audit index + errata + PR #20 baseline. No asumir que estos SHA siguen siendo HEAD.

---

# 22. Referencias de código y evidencia GitHub

Las siguientes URLs son referencias de navegación; la evidencia técnica válida es path + SHA expuesto arriba.

### Repositorio y PRs
- Repo: https://github.com/Neopram/whetzy-intelligence
- PR #8: https://github.com/Neopram/whetzy-intelligence/pull/8
- PR #10: https://github.com/Neopram/whetzy-intelligence/pull/10
- PR #11: https://github.com/Neopram/whetzy-intelligence/pull/11
- PR #12: https://github.com/Neopram/whetzy-intelligence/pull/12
- PR #13: https://github.com/Neopram/whetzy-intelligence/pull/13
- PR #14: https://github.com/Neopram/whetzy-intelligence/pull/14
- PR #15: https://github.com/Neopram/whetzy-intelligence/pull/15
- PR #16: https://github.com/Neopram/whetzy-intelligence/pull/16
- PR #17: https://github.com/Neopram/whetzy-intelligence/pull/17
- PR #18: https://github.com/Neopram/whetzy-intelligence/pull/18
- PR #19: https://github.com/Neopram/whetzy-intelligence/pull/19
- PR #20: https://github.com/Neopram/whetzy-intelligence/pull/20
- PR #22: https://github.com/Neopram/whetzy-intelligence/pull/22
- PR #23: https://github.com/Neopram/whetzy-intelligence/pull/23

### Ficheros clave
- Mission Control: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/mission_control.py
- Mission Control tests: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/tests/test_mission_control.py
- Runtime: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/runtime.py
- RuntimeHost: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/runtime_host.py
- Owner auth: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/owner_auth.py
- Policy: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/policy.py
- Scheduler: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/scheduler.py
- Coordination: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/coordination.py
- Accounting: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/accounting.py
- ArtifactVault: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/artifact_vault.py
- Bootstrap: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/bootstrap.py
- Profiles: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/src/wi/profiles.py
- Local verification: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/scripts/verify_local.py
- CI: https://github.com/Neopram/whetzy-intelligence/blob/feature/master-continuation-execution-program/.github/workflows/ci.yml
- Transformation acceptance: https://github.com/Neopram/whetzy-intelligence/blob/program/wi-2.0-master-transformation/config/wi_2_0_transformation_acceptance.json
- Legacy crosswalk: https://github.com/Neopram/whetzy-intelligence/blob/program/wi-2.0-master-transformation/config/legacy_control_to_capability_crosswalk.json
- Audit index: https://github.com/Neopram/whetzy-intelligence/blob/audit/wi-code-reality-and-closure-plan/docs/WI_AUDIT_PROGRESS_AND_EVIDENCE_INDEX_2026-11-26.md
- Mission Control errata: https://github.com/Neopram/whetzy-intelligence/blob/audit/wi-code-reality-and-closure-plan/docs/WI_MISSION_CONTROL_AUTHORIZATION_AUDIT_ERRATA_2026-11-26.md
- Route inventory: https://github.com/Neopram/whetzy-intelligence/blob/audit/wi-code-reality-and-closure-plan/docs/WI_MISSION_CONTROL_ROUTE_INVENTORY_2026-11-26.md

### Fuentes legales oficiales consultadas
- GDPR Regulation (EU) 2016/679, Articles 3–4: https://eur-lex.europa.eu/eli/reg/2016/679
- NIS2 Directive (EU) 2022/2555, Articles 2–3 and Annexes I–II: https://eur-lex.europa.eu/eli/dir/2022/2555/en
- DORA Regulation (EU) 2022/2554, Article 2 and application date: https://eur-lex.europa.eu/eli/reg/2022/2554/oj?uri=CELEX%3A32022R2554
- AI Act consolidated text as at 27 July 2026: https://eur-lex.europa.eu/eli/reg/2024/1689
- AI Act Annex III: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32024R1689
- ePrivacy Directive 2002/58/EC: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32002L0058
- MiCA Regulation (EU) 2023/1114: https://eur-lex.europa.eu/eli/reg/2023/1114/oj/eng

---

## Conclusión

WI ya tiene una cantidad considerable de arquitectura y código útil, y sus decisiones más valiosas son precisamente las que mantienen al Founder en control: identity boundaries, default-deny, tools disabled, provider opt-in, paper-only finance, separate personal stores, review gates, no auto replay of uncertain external effects and no silent Whetzy access.

El problema central no es falta de ideas ni falta de módulos. Es la distancia entre primitives, integración, pruebas ejecutadas y operación demostrada. La forma correcta de avanzar es cerrar ese espacio por paquetes pequeños, con un SHA fijo, test reproducible, revisión independiente y evidencia que sobreviva a una sesión nueva.

**Siguiente paso obligatorio: cerrar W0 de verdad y resolver los dos defectos de configuración/bootstrap antes de habilitar un único agente piloto.**
