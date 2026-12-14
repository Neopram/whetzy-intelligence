# Horas/trabajo — Whetzy Intelligence (WI)
**Corte:** 2026-11-29 15:37 (Europe/Athens)  
**Repositorio:** [Neopram/whetzy-intelligence](https://github.com/Neopram/whetzy-intelligence)  
**Autoridad:** Founder / Owner (FGT)  
**Misión:** WI · Autonomous Business Intelligence Institution  
**Tipo de registro:** auditoría documental de estado, estimación de esfuerzo y scorecard de cobertura  
**Rama base observada:** `main`  
**SHA base observado:** `9365ade014114d50c90f57c3048faf9779199f9d`  
**Rama de este informe:** `docs/horas-trabajo-2026-11-29`  
**Política:** documentación solamente; no activa runtime, agentes, proveedores, integraciones, finanzas, despliegues ni operaciones externas.

> Este informe separa arquitectura, código, integración, pruebas, verificación y operación. Los porcentajes son estimaciones de cobertura funcional, no mediciones de productividad ni prueba de autonomía institucional.

## 1. Resumen ejecutivo

WI ya ha superado la fase de una simple idea o un documento de arquitectura. El repositorio contiene una base ejecutable en Python, servicios de gobierno y conocimiento, runtime y scheduler, Mission Control, perfiles de agentes, divisiones, investigación financiera y una oficina virtual. También contiene un programa institucional amplio y una consolidación de trabajo en PR #25.

Sin embargo, la descripción correcta al corte es: **plataforma institucional en desarrollo con amplitud arquitectónica alta, implementación sustancial en ramas de integración, activación operativa restringida y verificación de release insuficiente**.

WI no debe medirse como si fuera solamente un SaaS convencional. Su objetivo es ser una capacidad interna del Founder: coordinar trabajo, investigar, crear oportunidades, ayudar a operar Whetzy y otras iniciativas, y conservar autoridad humana sobre decisiones reservadas.

| Indicador | Estado al corte |
|---|---|
| Rama principal | `main` |
| SHA principal | `9365ade014114d50c90f57c3048faf9779199f9d` |
| PR unificado candidato | [#25](https://github.com/Neopram/whetzy-intelligence/pull/25) |
| Head PR #25 | `e136d81d79654f60360cc05530e767b271119689` |
| PR de evolución runtime/procedencia | [#27](https://github.com/Neopram/whetzy-intelligence/pull/27) |
| Head de PR #27 | `fbadee670e62ad9613213f191fbd0bdea7c09554` |
| PR #25 | OPEN; base `main`; no fusionado |
| PR #27 | OPEN; base `integration/wi-single-release-2026-11-28`; no fusionado |
| Cambios declarados en PR #25 | 586 archivos; +114.839 / -1.537 líneas |
| Workflow PR-triggered devuelto para SHA #25 y #27 en esta consulta | 0 runs encontrados |
| Pruebas exact-SHA verificadas en esta auditoría | Ninguna |
| Producción validada | No |
| Release | NOT READY TO MERGE OR DEPLOY según el handoff del candidato |

### No confundir los estados

- `main` está en `9365ade...`; no contiene automáticamente todo lo que existe en PR #25.
- PR #25 consolida una gran cantidad de trabajo, pero sigue abierto.
- PR #27 es un hijo de la rama de integración de #25; no sustituye al candidato #25 ni debe fusionarse por separado contra `main`.
- Las cifras del registro de aceptación corresponden al candidato unificado y a su handoff, no deben presentarse como estado de producción.

## 2. Evidencia del candidato unificado

El handoff `docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md` documenta:

- PR #25 abierto/no fusionado y 586 archivos cambiados en la actualización observada.
- Registro canónico de 214 controles: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED.
- Gates históricos W0–W11: W0–W10 IN_PROGRESS y W11 BLOCKED; ninguna de las 12 waves cerrada.
- Las taxonomías de waves, fases 00–20 y ten-leap son distintas y no deben mezclarse en un denominador.
- Runtime host preparado, pero detenido por defecto; workers, operaciones y proveedores permanecen dormidos hasta activación explícita.
- Perfiles y curricula de Academy registrados, pero no equivalen a agentes activos, evaluados o cualificados.
- Whetzy permanece como compartimento independiente; la integración sigue desactivada/read-only-first.
- Investigación financiera en modo research-only: no equivale a feeds de mercado licenciados, ejecución de órdenes ni custodia.
- El handoff declara que no hay tests ejecutados sobre el SHA exacto del candidato, y que faltan E2E, revisión independiente, recovery, backups y aprobación final de release.

### 2.1 Registro de aceptación: cálculo exacto

| Estado del control | Cantidad | % de 214 |
|---|---:|---:|
| PASS | 4 | 1,87% |
| IN_PROGRESS | 141 | 65,89% |
| NOT_STARTED | 67 | 31,31% |
| BLOCKED | 2 | 0,93% |
| WAIVED | 0 | 0,00% |
| **Total** | **214** | **100,00%** |

**Este 1,87% mide controles aceptados, no el porcentaje de código implementado ni el valor arquitectónico de WI.** No usarlo como score de producto. A la inversa, una estimación alta de implementación no permite afirmar que el sistema esté aceptado.

## 3. Qué existe hoy — mapa de capacidades

### Institución y gobierno

- Modelo jerárquico Founder / Owner, dirección global, divisiones, departamentos, equipos y agentes.
- Registros de departamentos, equipos, perfiles, roles, clearance y políticas.
- Separación entre Institutional Operations, Business Ventures & Revenue y negocios/divisiones independientes.
- Consejo, votaciones, aprobación FGT, audit trail y controles de autoridad.
- Programas de Agent Academy, mentoría y carrera.
- Diferencia explícita entre perfil declarado, competencias observadas y competencias evaluadas.

**Límite:** los registros no prueban que existan trabajadores digitales activos. El handoff informa que los 39 perfiles están registrados, pero no hay principales de runtime habilitados ni asignaciones de presencia activas.

### Runtime, ejecución y coordinación

- Kernel/runtime autenticado y controles de sesión.
- Despacho de tareas y políticas de autorización.
- Scheduler con leases, retries, checkpoints y estados.
- Operaciones y recuperación de acciones inciertas.
- Contexto y evidencias con procedencia.
- Adaptadores y catálogo de proveedores.

**Límite:** host PREPARED_NOT_STARTED por defecto; trabajadores dormidos; no se ha probado un ciclo continuo multiagente de producción. PR #27 agrega defensas importantes de cualificación y procedencia, pero sus tests se declaran authored/not executed.

### JARVIS, Mission Control y Founder Direct Line

- Superficie de Mission Control y paneles de gobierno.
- Canal persistente FGT / Owner y bandejas de comunicación.
- Tareas, misiones, artefactos, estados y registros.
- Proyección de presencia y espacios de trabajo.
- Arquitectura de coordinación y rol de JARVIS como Chief of Staff.

**Límite:** una cola persistente no prueba entrega a un agente activo; una interfaz no prueba que cada acción tenga un round trip autenticado; el mapa de oficina no equivale a una institución 3D viva.

### Conocimiento, investigación y memoria

- Knowledge Registry/Store, fuentes, claims, evidencias y revisión.
- Intake público acotado, hashing y cuarentena.
- Safe fetcher HTTPS con allowlist y validación de redirects/DNS.
- RSS/Atom y servicios de investigación.
- Institutional Graph y procedencia contextual.
- AQIL y catálogo de datasets/proveedores.

**Límite:** allowlists y proveedores permanecen desactivados o no verificados; fuentes en cuarentena no son conocimiento aprobado; el grafo no está completamente conectado al RuntimeHost.

### Inteligencia financiera y economía

- Estudios de mercado, taxonomías de activos/estrategias, dossiers y revisión independiente.
- Treasury y lectura de runway/presupuesto.
- Signal workflow research-only.
- Portafolio, riesgo, análisis y conceptos de economía de agentes.

**Límite:** sin vendors/feed de mercado activos ni licencias comprobadas; sin broker adapter, órdenes, trading ni custodia. No se ha verificado ninguna rentabilidad o ventaja financiera.

### Whetzy y ventures

- Stewardship de producto y separación de compartimentos.
- Integración conceptual y contratos read-only-first.
- Catálogo de ventures, estudios y oportunidades.
- Studios y perfiles candidatos.

**Límite:** integración WI↔Whetzy desactivada; los studios y roles candidatos no equivalen a operaciones comerciales activas ni ingresos.

## 4. Scorecard exhaustivo de cobertura funcional

**Escala:** cobertura estimada de implementación identificable en el candidato y el árbol inspeccionado. No es aceptación, integración completa ni producción. La cobertura de candidato PR #25 se indica como tal; no debe atribuirse a `main` hasta que se integre.

| Dominio | Cobertura estimada | Implementación | Integración | Tests / verificación | Producción | Pendiente principal |
|---|---:|---|---|---|---|---|
| Constitución, Founder authority y governance | 80% | Amplia | Parcial/alta | No exact-SHA | No | Enforcement completo y pruebas de bypass |
| Divisiones, departamentos y org chart | 80% | Registros y modelos | Parcial | Validación estática parcial | No | Alinear registros, controles y asignaciones |
| Agentes, perfiles y roster | 75% | 39 perfiles registrados | Parcial | No evidencia de competencia activa | No | Runtime principals, cualificación y asignación |
| Agent Academy / aprendizaje | 60% | Curricula y rutas registradas | Parcial | Tests no ejecutados en candidato | No | Enrollment, evaluación y certificación de skills |
| Agent runtime / execution kernel | 65% | Kernel y controles sustanciales en candidato | Parcial | No exact-SHA | No | Round trips completos, sesiones y aislamiento |
| Mission compiler / task dispatch | 55% | Fundamentos de tareas | Parcial | No exact-SHA | No | Plan multi-step, dependencias y aceptación |
| Scheduler / workers | 60% | Queue, leases, retries y checkpoints | Parcial | No exact-SHA | Dormido | Activación controlada, watchdog y DLQ |
| Runtime lifecycle / safe shutdown | 55% | Controles de lifecycle | Parcial | No exact-SHA | Dormido | Crash/restart/kill y pruebas de recursos |
| JARVIS Executive Intelligence | 55% | Contratos y superficies | Parcial | No exact-SHA | No | Loop real de intake, planificación y seguimiento |
| Mission Control | 65% | UI y workspaces | Parcial | E2E pendiente | No | Matriz completa de rutas y acciones autenticadas |
| Founder Direct Line / mailbox | 55% | Persistencia y cola | Parcial | No exact-SHA | No | Entrega a agente activo, ACK y retry |
| HQ virtual / oficina | 60% | Floorplan 2D y proyección visual | Parcial | Browser E2E pendiente | No | Render 3D completo, eventos runtime y editor |
| Memoria histórica / continuidad | 55% | Registros y servicios | Parcial | No exact-SHA | No | Retención, recuperación, ACL y migración de modelos |
| Knowledge Registry / evidence | 65% | Servicios y modelos | Parcial | No exact-SHA | No | Ciclo completo source→claim→review→approved |
| Web research / PDF ingestion | 55% | Fetcher y pipeline acotado | Parcial | No exact-SHA | No | Allowlist, malware scan, indexación y evaluación |
| Institutional Graph | 45% | Almacenamiento y relaciones | Baja/parcial | No exact-SHA | No | Wiring RuntimeHost y temporal snapshots |
| Decision intelligence / journal | 50% | Envelope y write façade documentados | Parcial | No exact-SHA | No | End-to-end auth, persistencia y replay |
| Research / AQIL | 60% | Pipeline y catálogos | Parcial | No exact-SHA | No | Rights gate, datasets y validación independiente |
| Market intelligence / signals | 45% | Dossier y workflow research-only | Parcial | No exact-SHA | No | Feeds licenciados, freshness y calibración |
| Quantitative research | 45% | Taxonomías y módulos | Parcial | No exact-SHA | No | Datos reales, backtests reproducibles y revisión |
| Treasury / accounting | 50% | Read-only foundations | Parcial | No exact-SHA | No | Ledger, conciliación y reporting comprobado |
| Agent economy / rewards | 40% | Diseño y controles | Baja/parcial | No exact-SHA | No | Economía simulada y métricas auditables |
| Wallets / custody | 20% | Contratos/manifest read-only | No | No | Desactivado | No conectar claves; revisión de threat model |
| Token intelligence | 40% | Research foundations | Parcial | No exact-SHA | No | Separar investigación de emisión/ejecución |
| Venture Foundry / opportunities | 55% | Catálogos y plantillas | Parcial | No exact-SHA | No | Validación de oportunidad y experimentos reales |
| Whetzy product stewardship | 55% | Servicios y límites de integración | Parcial | No exact-SHA | No | Conector read-only y autorización FGT |
| Integración con Whetzy | 20% | Manifest/contratos | No activa | No | Desactivada | Credenciales, tenant sintético y contract tests |
| Model provider registry | 55% | Catálogo/adaptadores | Parcial | No exact-SHA | Proveedores apagados | Keys, quotas, terms, privacy y benchmarks |
| Model routing / cost control | 45% | Políticas y selección | Parcial | No exact-SHA | No | Medición real de coste y fallback |
| Security / privacy / clearance | 60% | Modelo y guards | Parcial | Revisión independiente pendiente | No | Threat model, pruebas negativas y secretos |
| Audit / provenance / evidence | 60% | Ledger y manifests | Parcial | No exact-SHA | No | Independencia, inmutabilidad y verificación externa |
| Integrations / connectors | 35% | Registros y adaptadores | Baja | No exact-SHA | No | OAuth, credenciales, scopes y revocación |
| Notifications / external channels | 25% | Contratos y colas | No | No | Desactivado | Transporte, entrega, consent y retry |
| CI / automated tests | 30% | Suite y workflow | No verificado | No exact-SHA | No | Ejecutar unified verifier en SHA fijado |
| E2E / browser / accessibility | 25% | Algunas pruebas/superficies | Parcial | No ejecutado | No | Round trips y accesibilidad real |
| Migrations / storage / recovery | 45% | Persistencia local y mecanismos | Parcial | No exact-SHA | No | Multi-process, crash, backup y restore |
| Observability / operations | 35% | Logs y health foundations | Parcial | No exact-SHA | No | Métricas, alertas, runbooks y SLO |
| Deployment / environments | 15% | Configuración y runbooks | Baja | No verificado | No | Topología privada aprobada y smoke |
| Commercial/legal readiness | 20% | Documentación inicial | Baja | No | No | Licencias, términos, costes y entidad |
| Documentation / architecture | 90% | Muy extensa | Parcialmente reconciliada | Inventarios estáticos parciales | N/A | Reducir contradicciones y enlazar evidencia |

### Lectura del scorecard

- **Valor arquitectónico:** alto. WI ya tiene una visión institucional diferenciada, límites de autoridad y múltiples dominios especializados.
- **Amplitud de implementación:** alta en el candidato de integración; moderada en `main` por la cantidad de trabajo que sigue fuera de la rama principal.
- **Integración operativa:** media-baja; runtime y conectores permanecen dormidos o restringidos.
- **Verificación:** baja; los tests escritos no son tests ejecutados.
- **Producción:** no demostrada. No debe anunciarse como empresa autónoma funcionando.

No se calcula un promedio global: los porcentajes por dominio no tienen igual peso ni son métricas homogéneas. El registro 4/214 PASS es el indicador de aceptación disponible, no una media de implementación.

## 5. Horas de trabajo — estimación de cierre

Se conserva el baseline anterior de esfuerzo equivalente para el alcance operativo principal:

| Bloque | Horas profesionales equivalentes |
|---|---:|
| Runtime, seguridad de sesión y policy enforcement | 30–45 h |
| Mission Control, JARVIS y Founder Direct Line | 20–35 h |
| Scheduler, workers, recuperación y observabilidad | 25–40 h |
| Conocimiento, evidencia, memoria y conectores | 20–35 h |
| Model routing, presupuesto y proveedores | 15–25 h |
| Whetzy boundary y pruebas de integración | 10–20 h |
| CI, E2E, seguridad, backup/restore y release | 25–37 h |
| **Estimación consolidada previa** | **145–237 h** |

Las partidas son una descomposición orientativa con solapamientos; 145–237 h es el baseline consolidado anterior y no debe sumarse de nuevo a sus filas.

**No incluye** convertir todas las ideas futuras de WI en una empresa plenamente autónoma, contratar fuentes de datos comerciales, crear una flota multi-VM, desplegar proveedores de pago, ni activar operaciones financieras. La visión estratégica completa requiere un backlog separado y una nueva estimación por fases.

## 6. Bloqueos y acciones para cerrar

| Prioridad | Bloqueo | Acción verificable | Criterio de salida |
|---|---|---|---|
| P0 | PR #25 abierto y enorme | Congelar SHA, revisar dependencias y cambios críticos por paquetes | Diff reconciliado, revisión y CI verde |
| P0 | PR #27 hijo de #25 | Revisar como extensión, no como release independiente | Regresión de evidencia/contexto ejecutada |
| P0 | 4/214 controles PASS | Priorizar controles P0 y convertirlos en pruebas reproducibles | Registry actualizado con evidencia exacta |
| P0 | Runtime dormido | Ejecutar piloto local sintético con un principal autorizado | Crear→asignar→ejecutar→auditar→recuperar |
| P0 | Seguridad de Mission Control | Ejecutar matriz anónima/Agent/Owner en rutas y mutaciones | Sin acceso no autorizado; tests en CI |
| P0 | CI exact-SHA ausente | Ejecutar `scripts/verify_wi.py` en candidato fijado | Reporte con SHA, entorno y artefactos |
| P0 | Recovery / budget reservation | Pruebas de crash, incertidumbre, replay y conciliación | Estados terminales o recuperables |
| P1 | Knowledge / source allowlists | Mantener cuarentena hasta revisar derechos y seguridad | Source dossier aprobado y fetch reproducible |
| P1 | Proveedores LLM | Activar primero fake/local adapters; benchmark sin coste | Quota, privacidad y costes verificados |
| P1 | HQ / 3D | E2E de superficies existentes y roadmap incremental | Accesibilidad, responsive y render estable |
| P1 | Financial Intelligence | Mantener research-only; validar datasets y licencias | Evidencia de fuente, freshness y revisión |
| P1 | Whetzy connector | Tenant sintético, read-only y scopes mínimos | Contract tests y separación confirmada |
| P1 | Deploy / backup | Diseñar topología privada y probar restore | Runbook y rollback ensayados |

## 7. Registro de evidencia y cambios

| Evidencia | Referencia | Qué demuestra | Qué no demuestra |
|---|---|---|---|
| SHA main | `9365ade014114d50c90f57c3048faf9779199f9d` | Snapshot de `main` | Todo el candidato #25 |
| PR #25 | [Unified release candidate](https://github.com/Neopram/whetzy-intelligence/pull/25) | Consolidación abierta de PR #1–#24 | Aceptación o deploy |
| PR #27 | [WI 3.0 runtime evidence](https://github.com/Neopram/whetzy-intelligence/pull/27) | Evolución de runtime/procedencia abierta | Tests ejecutados |
| Handoff | `docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md` | Registro de 214 controles y límites operativos | Evidencia de producción |
| Auditoría PR #23 | `docs/WI_CODE_REALITY_DEEP_AUDIT...` y crosswalks | Inventario amplio de código/tests/docs | Suite ejecutada o cierre completo |
| Workflow lookup | SHA #25/#27: 0 PR-triggered runs devueltos en la consulta | No hay run visible por esa consulta | No demuestra que ningún workflow manual exista |

## 8. Checkpoint de cierre de la noche

Añadir una fila al terminar cada ciclo. No sobrescribir snapshots anteriores.

| Hora local | SHA main | SHA PR #25 | SHA PR #27 | Tests ejecutados | PASS | FAIL | SKIP | Controles PASS/214 | Hallazgos | Estado |
|---|---|---|---|---|---:|---:|---:|---:|---|---|
| 15:37 | `9365ade01411` | `e136d81d7965` | `fbadee670e62` | No ejecutados en esta auditoría | N/D | N/D | N/D | 4/214 (handoff) | Runtime dormido; no release exact-SHA | Baseline |

### Plantilla para la siguiente actualización

- **Fecha/hora:**
- **SHA main y SHA candidato:**
- **PRs/commits añadidos:**
- **Tests realmente ejecutados (comando y entorno):**
- **PASS / FAIL / SKIP:**
- **Controles aceptados con evidencia:**
- **Cambios de runtime/principals/proveedores:**
- **Incidentes, recovery y rollback:**
- **Integraciones habilitadas/deshabilitadas:**
- **Porcentaje que cambia y por qué:**

## 9. Regla de aceptación

WI se considera operativa en su alcance principal cuando FGT puede crear una misión, asignarla a un principal autorizado, ejecutar un trabajo acotado, inspeccionar artefactos y procedencia, recibir una decisión o resultado, detener el sistema y recuperarlo tras un fallo, todo con controles, observabilidad y evidencia exact-SHA.

La institución no se considera autónoma por tener 39 perfiles, 22 departamentos, una oficina virtual o un catálogo de modelos. La prueba es un ciclo real y repetible de trabajo bajo autoridad del Founder, con permisos y límites que no puedan ser eludidos.

**Estado al corte: NO LISTA PARA MERGE NI DEPLOY.**  
**Siguiente prioridad:** verificar el runtime y el ciclo de misión de extremo a extremo en entorno local/sintético, antes de activar proveedores, trabajadores persistentes o integraciones externas.


## 10. Reconciliación posterior al corte — 2026-11-29

Este suplemento actualiza las referencias Git sin reescribir los porcentajes históricos del scorecard ni convertir código/test escrito en aceptación.

| Referencia | SHA / estado |
|---|---|
| `main` | `9365ade014114d50c90f57c3048faf9779199f9d` |
| PR #25 | `e136d81d79654f60360cc05530e767b271119689` — OPEN / DRAFT |
| PR #27 | `a29b01b23cb88a72d41b2876898a835337810fc3` — OPEN / DRAFT |
| PR #29 checkpoint | `45b5f342cf92e4b972e36d60c3a4e129e15beee6` — merge de dos padres; reconciliado |
| PR #29 head al iniciar revisión | `23332699323fc0458bdf2de8e5529df546a96768` |
| PR #29 comparación contra #27 | 52 ahead / 0 behind; GitHub `mergeable=true` |
| Estado de PR #25/#27/#29 | Todos OPEN / DRAFT / no fusionados |

### Evolución técnica posterior al scorecard original

- JARVIS ya dispone de un puente autenticado MissionContract → plan persistido e inerte, con aprobación FGT separada.
- La vinculación de tareas a alcance/entregables, la inmutabilidad del contenido del plan y el allowlist de herramientas están presentes en el código de PR #27.
- El límite de concurrencia del DAG se calcula por ancho de antichain, con prueba de regresión escrita.
- WI OS añade clasificación de resultados inciertos del proveedor y bloqueo de reintentos automáticos; se conservan las reservas estimadas de proveedor y cómputo auxiliar.
- Estas mejoras amplían la implementación candidata, pero sus nuevas regresiones siguen AUTHORED / NOT EXECUTED / NOT ACCEPTED.

### Verificación exact-SHA

No se ejecutaron tests ni CI en esta sesión. El workflow de candidato es manual-only (`workflow_dispatch`); el conector no permite despacharlo y el entorno de ejecución no pudo resolver GitHub para clonar el repositorio. El verificador oficial requiere checkout Git completo y limpio. El harness Playwright de browser E2E tampoco está configurado.

**El 4/214 PASS y los porcentajes por dominio permanecen como snapshot histórico, no como una medición actualizada tras las nuevas implementaciones. No se recalculan sin ejecutar y revisar la evidencia correspondiente.**


## 11. Último refresh de referencias — 2026-11-29

- PR #27 live head: `a29b01b23cb88a72d41b2876898a835337810fc3`.
- PR #29 live head al último refresh: `e98adb634371e71d9c071edab597513698cf9fb2`.
- Comparación directa por refs de rama: 55 commits ahead / 0 behind; merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; GitHub reporta PR #29 mergeable=true.
- `main` permanece en `9365ade014114d50c90f57c3048faf9779199f9d`; PR #25/#27/#29 siguen OPEN / DRAFT / unmerged.
- La consulta de workflows disponible filtra eventos PR y no devolvió un run para el SHA revisado. Como el workflow es manual-only, esa consulta no confirma ni descarta ejecuciones `workflow_dispatch`; esta sesión no lanzó ninguna y la conexión no expone acción para hacerlo.
- No se ejecutaron pruebas exact-SHA. No hay PASS/FAIL nuevo ni cambio autorizado en los porcentajes históricos.


## 12. JARVIS roadmap correction and final branch refresh — 2026-11-29

- PR #29 child branch head before the final handoff-only commit: `16133ee315b50060afcdef5eda599f75509e6059`.
- At that point, direct comparison with PR #27 was 56 commits ahead / 0 behind, merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; PR #29 remained OPEN / DRAFT / mergeable.
- Six high-level documents were reconciled to distinguish the non-persisting MissionContract preview route from the authenticated MissionPlan proposal route, inert AWAITING_APPROVAL persistence and separate FGT Owner dispatch.
- The exact DAG antichain width, task scope/deliverable bindings, append-only plan protections and runtime tool allowlist are now reflected in the JARVIS/roadmap documentation.
- The final handoff-only commit after this snapshot must be resolved from the live branch before running tests.
- No tests or CI runs were executed; no acceptance percentage or control status was promoted.


## 13. Último snapshot tras corregir la procedencia de cualificación — 2026-11-29

- PR #29 live head: `7157c19affcc6be49a57b9be4a6b08f6ce6ad4c6`.
- PR #27 parent live head: `a29b01b23cb88a72d41b2876898a835337810fc3`.
- Comparación directa por refs: 60 commits ahead / 0 behind; 21 rutas cambiadas; GitHub reporta PR #29 OPEN / DRAFT / mergeable=true.
- La documentación de reconciliación ahora marca como histórica la observación antigua de que la cualificación de skills solo se verificaba al iniciar RuntimeHost. PR #27 ya contiene snapshot de evidencia en dispatch y revalidación post-claim/final-provider; el team optimizer completo sigue abierto.
- `main` sigue en `9365ade014114d50c90f57c3048faf9779199f9d`. PR #25/#27/#29 siguen sin fusionar.
- No se ejecutó ningún test sobre este SHA y no se promovió ningún control de aceptación. No hay porcentaje recalculado.


## 14. Último avance WI OS — independencia del revisor y clearance — 2026-11-29

- PR #29 latest branch head: `031efb3ab63bbe72697c398a6fb81f2baba1f29f`.
- Comparación directa con PR #27: 81 commits ahead / 0 behind; merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; 21 rutas cambiadas.
- El scheduler aplica clearance C0–C5 y membresía explícita de compartimento a la clasificación de la tarea durante revisión y aceptación final.
- Añadida regla de independencia adicional: el autor de la tarea no puede ser el evaluador Academy que habilita al revisor para revisar esa misma tarea.
- Añadidas regresiones para denegar revisores sin compartimento, evaluadores sin compartimento y evaluadores de cualificación que sean el autor. Se actualizan fixtures positivos con grants explícitos y se comprueba la metadata de clearance en el evento de revisión.
- La regresión de timeout/cancelación del proveedor preserva resultado UNKNOWN e información de proveedor en la auditoría.
- Todo lo anterior está implementado como fuente de código y pruebas, pero **los tests continúan AUTHORED / NOT EXECUTED**. No hay CI run para el SHA exacto. No se recalculan porcentajes ni se promueve ningún PASS.
- Reserva/capacidad/expiración/reasignación de revisores, fuente organizacional de conflictos, test de reinicio/concurrencia, Browser E2E y auditoría independiente continúan abiertos.
- `main` permanece en `9365ade014114d50c90f57c3048faf9779199f9d`; PR #25/#27/#28/#29 permanecen OPEN / DRAFT / unmerged.


## 15. Reasignación de tareas y autoría inmutable del entregable — 2026-11-29

- PR #29 latest branch head: `ca444bd492a8511e13805475776213f1a7404847`.
- Comparación directa con PR #27: 89 commits ahead / 0 behind; merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; 21 rutas cambiadas.
- `review_submission` usa el autor persistido en `task_submissions.agent_id`, cargado dentro de la transacción, en lugar de inferir la autoría desde la asignación actual de la cola.
- La aceptación final enlaza al agente que posee el lease verificado.
- La regresión modifica la asignación de la cola después del envío: el autor original sigue sin poder revisarse ni ser evaluador Academy del revisor.
- La independencia del revisor ahora incluye: sesión real, departamento, clearance y compartimento de tarea, skill/evidencia Academy actual, evaluador distinto del revisor y del autor, y autoría vinculada al entregable.
- **Tests escritos, no ejecutados.** No hay Actions run para este SHA exacto. No se recalculan porcentajes ni se promueven PASS.
- Reserva/capacidad/expiración/reasignación de revisores, fuente organizacional de conflictos, crash/restart/concurrency, Browser E2E y auditoría independiente siguen abiertos.
- `main` permanece en `9365ade014114d50c90f57c3048faf9779199f9d`; PR #25/#27/#28/#29 siguen OPEN / DRAFT / unmerged.


## 16. Protección de independencia en aceptación final — 2026-11-29

- PR #29 current latest head: `22ce35abf1ebe5fdf1619698ca5bb5fce30fc9dc`.
- Comparación directa con PR #27: 92 commits ahead / 0 behind; merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; 21 rutas cambiadas.
- Además de la regresión de `review_submission`, se añade `test_task_author_cannot_certify_final_acceptance_evaluator` para el cierre `complete`: si el autor evalúa la evidencia Academy del revisor, el scheduler deniega la aceptación, conserva el lease y no registra `task.accepted`.
- La regresión de revisión cubre la reasignación mutable de la cola frente al autor persistido en `task_submissions.agent_id`.
- Tests permanecen escritos y NO ejecutados. No hay Actions run para este SHA exacto. No se recalculan porcentajes ni se promueven PASS.
- Reserva/capacidad/expiración/reasignación de revisores, fuente de conflictos de interés, pruebas de reinicio/concurrencia, Browser E2E y auditoría independiente siguen pendientes.
- `main` se mantiene en `9365ade014114d50c90f57c3048faf9779199f9d`; PR #25/#27/#28/#29 siguen OPEN / DRAFT / unmerged.


## 17. Integración canónica en main — 2026-11-29

Este corte registra la integración efectiva posterior a los snapshots históricos anteriores. No modifica retroactivamente los porcentajes ni convierte tests escritos en evidencia de ejecución.

| Elemento | Resultado |
|---|---|
| PR #25 — consolidación institucional | MERGED (squash); commit `ffbced1d6db16d7710dcaa1a494373f60f2d2c52`; 586 archivos en el PR fuente |
| PR #27 — evolución AOS | Integrado mediante PR sucesor #30; merge squash `47e86f6e63672c5e97de2d3ecd3ffb665550d0c3`; 35 rutas incrementales |
| PR #29 — WI OS / provider outcome integrity | Integrado mediante PR sucesor #31; merge squash `ec116081731a520478fd11b149c87f5f33a78b63`; 21 rutas incrementales |
| `main` | `ec116081731a520478fd11b149c87f5f33a78b63` |
| PR #28 — este informe | Integración documental preparada como PR sucesor #32 |
| PR #26 | Se conserva como referencia histórica; la hoja de integración #25 declara que su roadmap canónico ya fue portado |
| Verificación exact-SHA | No ejecutada en este corte; no se declara PASS |
| Despliegue de WI | No realizado |

### Reconciliación de la línea de publicación

La integración conserva la historia de los PR fuente como padres de reconciliación y evita volver a introducir el delta completo de PR #25 al integrar sus ramas hijas. Los PR #30 y #31 son los sucesores de integración que aterrizaron en `main`; no son releases independientes.

### Estado de publicación e infraestructura

- El proyecto Railway disponible en esta cuenta es `whetzy`; su servicio API apunta a `Neopram/whetzy:master` y el otro servicio es PostgreSQL. No es un entorno de WI.
- No aparece un proyecto Vercel conectado a `Neopram/whetzy-intelligence`.
- El cutover runbook de WI mantiene Mission Control vinculado a loopback y prohíbe exponerlo directamente a Internet. Un despliegue remoto requiere una topología privada explícita y controles de red/autenticación apropiados.
- Por tanto, la integración de código en `main` está hecha; la publicación ejecutable de WI no se afirma ni se considera realizada.

### Estado de ejecución

El árbol integrado conserva el modelo preparado/no iniciado. No se activaron workers, principals, proveedores, credenciales, conectores externos, wallets, trading, movimientos financieros ni publicación externa. La cuenta Railway existente de Whetzy no fue modificada.

**Resultado del corte:** integración de código completada en `main`; despliegue de WI pendiente de un destino privado propio. Las cifras de aceptación del informe continúan siendo snapshots históricos.

## 18. Preparación de despliegue privado y operación local — 2026-11-29

**Rama:** `deploy/wi-private-readiness-2026-11-29`  
**Base:** `main@7512dce862b25f55249bdf4774022f6a8d71291e`  
**Estado:** cambios preparados en rama; no fusionados ni desplegados.

### Código y artefactos añadidos

- Modalidad de Mission Control para gateway privado con allowlist exacta de `Host` y `Origin` HTTPS. El modo predeterminado sigue siendo loopback-only.
- Contrato de despliegue privado que falla al iniciar cuando faltan el Host/Origin exactos o los secretos Owner.
- Excepción de health-check solo para `GET /api/health`, sin credenciales ni datos de negocio, en modo privado.
- Pruebas de contrato para loopback por defecto, binding privado, secretos, Host allowlist y Origin allowlist.
- Dockerfile Python 3.12 slim, usuario no-root, `/data` persistente, puerto 8765 y healthcheck de contenedor.
- `.dockerignore` para excluir secretos, bases de datos locales, caches y directorios de trabajo.
- Backup online SQLite con `sqlite3.Connection.backup`, `PRAGMA integrity_check` y comprobación de la cadena hash de `ledger_events`.
- Pruebas de backup para conservación del ledger y prohibición de sobrescritura de copias existentes.
- Lanzador PowerShell local que genera credenciales Owner una sola vez, las protege con DPAPI para el usuario Windows y mantiene Mission Control en loopback sin RuntimeHost.
- Perfil de despliegue JSON y runbook de operación, gateway, secretos, volúmenes, recuperación y fases futuras.

### Resultado de infraestructura

- El proyecto Railway existente es únicamente `whetzy` y apunta a `Neopram/whetzy:master`; no se modificó.
- Se intentó crear un proyecto Railway nuevo y separado para WI. Railway devolvió: `Your trial has expired. Please select a plan to continue using Railway.`
- No se creó proyecto WI, service, volumen, dominio, patch staged ni deployment. No se seleccionó plan de pago.
- Vercel no tenía proyecto conectado a este repositorio en el inventario previo.
- El gateway privado, DNS/origin y secretos de Owner en cloud todavía no existen.

### Estado exacto de validación y activación

- Tests nuevos: AUTHORED / NOT EXECUTED.
- Build Docker: NOT EXECUTED.
- Backup/restore: implementación añadida; NOT EXECUTED.
- Railway: BLOCKED — trial expired; no recursos.
- RuntimeHost: detached; `WI_PREPARE_RUNTIME_HOST=false`.
- Principals/agents: manifest vacío; disabled.
- Workers/schedulers: dormidos.
- Model providers: catálogo disabled.
- Research providers: disabled.
- Wallets: desconectadas/read-only design only.
- Live finance/trading/payments: disabled.
- Public Mission Control ingress: none.

**Resultado del corte:** WI tiene una ruta de despliegue local preparada y un diseño cloud privado explícito en una rama de revisión. No existe todavía despliegue cloud ejecutable. El siguiente paso externo requiere resolver deliberadamente el plan de Railway y seleccionar el gateway privado, no reutilizar la infraestructura de Whetzy.

## 19. Integración del paquete de despliegue — 2026-11-29

- PR #33 — [WI private deployment preparation and local operations](https://github.com/Neopram/whetzy-intelligence/pull/33) — MERGED.
- Merge commit: `33ac0112fe2bdeb7c967b24b2818657d7309883a`.
- `main` ahora contiene el modo privado exact Host/Origin, Dockerfile, healthcheck, lanzador local Windows, backup online SQLite, verificación de ledger, backup local con ACL y registro opcional de tarea diaria.
- Perfil de despliegue actualizado para que su source branch canónico sea `main`.
- Railway continúa sin proyecto WI: el intento de creación fue rechazado por expiración de la prueba; no se seleccionó plan y no se modificó Whetzy.
- No hubo build Docker, test exact-SHA, restore drill ni deployment cloud. Código integrado no equivale a instancia ejecutándose.
- RuntimeHost, workers, principals/agentes, proveedores, wallets, live finance y pagos permanecen desactivados.

**Estado:** paquete de despliegue integrado; instancia local aún no iniciada por esta sesión; despliegue cloud no provisionado.

## 20. Cloudflare Access loopback tunnel — 2026-11-29

**Rama:** `feat/wi-cloudflare-private-access-2026-11-29`  
**Base:** `main@2aebb30f62bc9eb10708daa35c34f824cb17855e`  
**Estado:** preparado en rama; no fusionado ni configurado en la cuenta Cloudflare.

### Cambios

- Mission Control incorpora `LOCAL_TRUSTED_TUNNEL`: mantiene el listener en `127.0.0.1`, exige Host upstream exacto `127.0.0.1:<PORT>`, HTTPS Origin exacto y los secretos Owner.
- El modo local-tunnel no puede combinarse con el modo de servicio privado Railway.
- `scripts/deploy_local.ps1` acepta `-PrivateTunnelOrigin` y configura únicamente la allowlist para ese origen.
- `config/cloudflared-wi.example.yml` define el servicio loopback y `httpHostHeader` exacto.
- `scripts/run_cloudflare_tunnel.ps1` comprueba UUID, hostname, Host override, destino loopback y credencial; aplica ACL a la credencial y valida el archivo de ingress antes de iniciar `cloudflared`.
- Añadidas regresiones para bind loopback, Host/Origin exactos, puerto, HTTPS obligatorio, secretos y exclusión mutua de los modos de red.
- Runbook actualizado con Access, DNS, orden de configuración y dependencias Windows.

### Condiciones externas todavía no ejecutadas

- Cloudflare Access Free anuncia $0/mes para equipos de menos de 50 usuarios; el Owner debe confirmar el plan y la zona en su propia cuenta.
- El hostname propuesto `wi-console.whetzy.com` solo se usa si `whetzy.com` está activo en Cloudflare. No se verificó la zona ni se creó el hostname.
- No se creó Cloudflare Access application, política Founder-only, Tunnel, ruta DNS ni credencial JSON.
- El túnel no se inició; el servidor local no se inició.
- Cloudflare debe tener la aplicación Access y una Allow policy Owner-only antes de publicar la ruta del túnel; si no, la aplicación podría quedar accesible a cualquier persona.
- La PC Windows debe permanecer encendida y conectada. Esta ruta no es una VM de cloud.

### Verificación

- Tests de modo local-tunnel: AUTHORED / NOT EXECUTED.
- `cloudflared` config validation: NOT EXECUTED.
- DNS/Access authentication: NOT EXECUTED.
- No se añadió ningún secreto a Git.

**Resultado:** alternativa de acceso remoto privado preparada para desplegar WI localmente sin Railway; todavía requiere configurar Cloudflare y ejecutar el primer arranque en Windows.

## 21. Cloudflare Access loopback tunnel integrated — 2026-11-29

- PR #35 — [Cloudflare Access loopback tunnel option](https://github.com/Neopram/whetzy-intelligence/pull/35) — MERGED.
- Merge commit: `d6b2e40f9e7b2926ce1765c9292865374e30be79`.
- Canonical `main` checkpoint: `d6b2e40f9e7b2926ce1765c9292865374e30be79`.
- WI now includes optional `LOCAL_TRUSTED_TUNNEL` mode; the application remains bound to literal `127.0.0.1`, requires exact `127.0.0.1:<PORT>` upstream Host and exact HTTPS Origin, and refuses combination with Railway/private-service mode.
- `scripts/deploy_local.ps1 -PrivateTunnelOrigin` prepares the local app; `scripts/run_cloudflare_tunnel.ps1` verifies local tunnel config and starts `cloudflared` after manual account setup.
- Account-side status: Cloudflare plugin/account connector not available; Cloudflare zone, Access application, Owner-only Allow policy, Tunnel UUID, credentials, DNS route and tunnel process remain NOT CONFIGURED.
- The proposed hostname `wi-console.whetzy.com` remains conditional on that DNS zone being active in the Owner Cloudflare account.
- No local server or Tunnel process has been started by this session; no DNS was modified.
- Tests for local tunnel network policy remain AUTHORED / NOT EXECUTED; `cloudflared ingress validate` not run.

**Result:** local remote-access software support integrated in `main`; external Cloudflare account setup and first Windows launch remain outstanding.

## 22. Windows Cloudflare Tunnel bootstrap automation — 2026-11-29

**Rama:** `ops/wi-cloudflared-windows-bootstrap-2026-11-29`  
**Base:** `main@c7bc73bf0362f1fd95d146910d72dda08f5af600`  
**Estado:** preparado en rama; no ejecutado en el host Windows.

### Automatización añadida

- `scripts/install_cloudflared.ps1`: descarga el MSI Windows AMD64 de la release oficial fijada, verifica siempre el SHA-256 del asset y valida Authenticode/editor Cloudflare cuando la firma está presente; solo acepta `NotSigned` si el hash coincide exactamente, y bloquea otros estados antes de pedir elevación UAC.
- `scripts/prepare_cloudflare_tunnel.ps1`: valida el Tunnel UUID en el JSON de credenciales, copia el JSON a `%LOCALAPPDATA%\WI\cloudflared`, restringe ACL del original/copia, `cert.pem` y config, escribe el `config.yml` loopback y ejecuta `cloudflared tunnel ingress validate`.
- `scripts/run_cloudflare_tunnel.ps1`: requiere `-AccessAppAndOwnerPolicyVerified`, valida hostname/UUID/origin/Host/credenciales, endurece ACL y después inicia el túnel.
- El runbook normaliza las secciones y contiene un único procedimiento secuencial de instalación, login, creación, preparación, DNS y arranque.

### Operaciones que el código no realiza

- No inicia sesión en Cloudflare, no crea Access application, no crea la Allow policy, no crea el Tunnel ni su DNS route.
- No publica DNS antes de que el Owner haya confirmado Access.
- No inicia `cloudflared` ni WI en este entorno GitHub.
- No instala el MSI en el Windows del Founder; el script espera ejecución local y autorización UAC.
- El switch `-AccessAppAndOwnerPolicyVerified` es una confirmación humana explícita, no una lectura de API ni prueba criptográfica de la política.

### Validación

- PowerShell: AUTHORED / NOT EXECUTED (no hay host Windows unido a esta sesión).
- Authenticode/instalador: NOT EXECUTED.
- `cloudflared tunnel ingress validate`: NOT EXECUTED.
- DNS/Access authentication: NOT EXECUTED.
- No hay secretos ni archivos de credenciales en Git.

**Resultado:** la fase de bootstrap Windows queda automatizada y documentada; la conexión real de cuenta y el primer arranque siguen pendientes.

### 22A. Revisión de seguridad adicional — 2026-11-29

- Se detectó y corrigió la cabecera truncada de `prepare_cloudflare_tunnel.ps1`; ahora el archivo se reescribió íntegramente y valida Tunnel UUID, hostname, credencial, Team name y AUD obligatorios.
- Se reescribió `run_cloudflare_tunnel.ps1` para validar exactamente un hostname público, origen `127.0.0.1:<PORT>`, `httpHostHeader` exacto, catch-all 404, credencial y `originRequest.access.required: true` con team/AUD exactos.
- `cloudflared` valida el JWT de Access (`Cf-Access-Jwt-Assertion`) antes de reenviar tráfico L7 al origen; este requisito está en el YAML generado y en el runner.
- Se cerró la excepción del endpoint `/api/health`: el bypass de Host solo está disponible para `PRIVATE_GATEWAY`; `LOCAL_TRUSTED_TUNNEL` conserva la allowlist exacta también en health.
- Se añadieron tests para asegurar que la excepción de health probe no aplica al túnel local.
- El launcher local queda alineado con `pyproject.toml`: Python 3.11+.
- Los scripts PowerShell, el MSI y `cloudflared ingress validate` siguen sin poder ejecutarse en esta sesión; no declarar validación ejecutada.

### 22B. Validación JWT obligatoria en el origen y compatibilidad Windows — 2026-11-29

- El YAML local ahora genera `originRequest.access.required: true`, `teamName` y `audTag`; `cloudflared` valida el `Cf-Access-Jwt-Assertion` antes de reenviar el tráfico L7 a Mission Control.
- `prepare_cloudflare_tunnel.ps1` exige `AccessTeamName` y `AccessApplicationAudienceTag`, comprueba el `TunnelID` dentro del JSON de credenciales, copia el JSON a `%LOCALAPPDATA%\WI\cloudflared`, protege las ACL y ejecuta la validación del ingress con el mismo `config.yml`.
- `run_cloudflare_tunnel.ps1` exige confirmación Owner-only de Access, Team name y AUD; comprueba que solo exista un hostname, origen loopback, Host exacto, catch-all 404, `required: true` y la credencial correcta.
- Ambos scripts localizan `cloudflared.exe` tanto en PATH como en las rutas MSI habituales de Program Files.
- La excepción de `GET /api/health` quedó limitada a `PRIVATE_GATEWAY`; la modalidad `LOCAL_TRUSTED_TUNNEL` no evita la validación de Host.
- El mínimo del lanzador Windows se alineó con `pyproject.toml` (Python 3.11+).
- El diff fue revisado estáticamente desde GitHub; PowerShell, MSI, Access, DNS y `cloudflared ingress validate` siguen sin ejecutarse en el host del Founder.

**Estado:** preparado en rama, aún no fusionado ni desplegado.

### 22C. Instalador reproducible con versión y checksum fijados — 2026-11-29

- `scripts/install_cloudflared.ps1` queda fijado a la release oficial `2026.11.2` de Cloudflare.
- Antes de Authenticode y UAC comprueba SHA-256 exacto del asset Windows AMD64 MSI: `b74b40da283fdbb45122b32af4d00b4227c80fb222c3b5ec0634a82f712c5836`.
- El perfil de despliegue almacena versión, URL de release y hash para revisión y futuras actualizaciones controladas.
- El instalador no sigue silenciosamente el alias `latest`; una actualización requiere cambiar explícitamente versión y checksum tras revisar la nueva release.
- La descarga, hash, firma y MSI siguen sin ejecutarse en el host Windows; evidencia de cuenta GitHub consultada para el asset/checksum, no prueba de instalación.

### 22D. Política de firma del MSI — 2026-11-29

- Se confirmó que el pipeline upstream genera el paquete MSI mediante `wixl`; no se presupone que todo asset MSI lleve firma Authenticode.
- El instalador exige siempre el SHA-256 publicado del release fijado. Si Authenticode está presente, debe ser válido y el editor debe identificar Cloudflare; si el estado es `NotSigned`, permite continuar únicamente tras validar el hash exacto. Cualquier otro estado bloquea.
- El runbook, índice y perfil de despliegue ya describen esta política; no afirmar que el MSI necesariamente está firmado.

## 23. Windows Cloudflare Tunnel bootstrap integrated — 2026-11-29

- PR #37 — `ops(deploy): complete Windows Cloudflare Tunnel bootstrap with Access JWT validation` — MERGED.
- Merge commit: `f19b28064a05f3f9bb31f534437b6cdd1bff3ff1`.
- Canonical base at the merge: `main@c7bc73bf0362f1fd95d146910d72dda08f5af600`.
- `main` now includes the pinned Cloudflare `2026.11.2` Windows AMD64 MSI installer; SHA-256 pin; conditional Authenticode validation; config generator with current Tunnel UUID, protected creds, Access team and AUD; `originRequest.access.required: true`; fail-closed runner with Owner policy attestation; and the health-probe Host-bypass guard.
- Cloudflare official release checksum confirmed for the Windows AMD64 MSI: `b74b40da283fdbb45122b32af4d00b4227c80fb222c3b5ec0634a82f712c5836`.
- Cloudflare docs confirm `cloudflared` validates `Cf-Access-Jwt-Assertion` using the exact Team name and application AUD before proxying L7 traffic to WI.
- No MSI installed, no PowerShell executed on the Windows host, no Cloudflare login/application/Allow policy/Tunnel/DNS route or Tunnel process created. No WI Mission Control server started.
- Tests remain authored/not executed on the final merge SHA. GitHub Actions reported no PR-triggered workflow run for the PR head at the time checked.
- RuntimeHost, workers, agent principals, model/research providers, wallet connections, live financial execution and payment services remain disabled.

**Result:** Windows Cloudflare bootstrap software integrated into `main`; first host setup and Cloudflare account-side configuration still pending. No remote access is claimed.

## 24. Reconciliación documental posterior a PR #37 — 2026-11-29

**Base documental:** `main@ba62d7f82417c9ac80038335371f829bebd85f95`  
**Rama:** `docs/wi-post-merge-consistency-2026-11-29`  
**Estado:** integrado mediante PR #39; solo modifica documentación y el perfil machine-readable, no altera código de ejecución.

- PR #39 se fusionó como `f13847014d3211cb9aa13408c96299ab6f725580`; su base documental era `ba62d7f82417c9ac80038335371f829bebd85f95`.
- El checkpoint canónico de documentación está ahora en `main@f13847014d3211cb9aa13408c96299ab6f725580`.
- PR #37 se fusionó como `f19b28064a05f3f9bb31f534437b6cdd1bff3ff1`; la rama principal avanzó posteriormente con un checkpoint de integración/estado a `ba62d7f82417c9ac80038335371f829bebd85f95`.
- El perfil mantiene `PREPARED_NOT_PROVISIONED` para el despliegue general y `SOFTWARE_INTEGRATED_ACCOUNT_NOT_CONFIGURED` para la ruta Cloudflare local. Esta distinción es intencional.
- Runbook y cutover ahora etiquetan las secciones de preparación escritas antes de fusionar PR #37 como snapshots históricos y remiten al checkpoint de merge posterior.
- La PR documental no habilita Access, DNS, Tunnel, servicios, workers, agentes ni ejecución financiera.
- Estado real no cambia: ningún MSI instalado; sin Cloudflare login/app/Allow policy/Tunnel credentials/DNS; sin servidor WI iniciado; validación exact-SHA aún pendiente.


## 25. Live repository reconciliation — 2026-11-30 (Europe/Athens)

**Exact main HEAD:** `fd4426fec9915e9290241a9a5d956c6a1996d83e`  
**Scope:** read-only repository reconciliation plus a separate pending PR for a manifest/test consistency correction.  
**Historical scorecards:** sections 1–24 above remain historical snapshots; no functional coverage percentages or acceptance PASS counts are recalculated by this addendum.

### Exact current-main inventory

The recursive Git tree returned 802 tracked paths at the recorded HEAD:
- 332 Python files across application and tests.
- 173 Python test files.
- 5 JavaScript/TypeScript/TSX files, including one JavaScript test.
- 76 JSON files.
- 345 Markdown files.

These are inventory counts only. They are not counts of passing tests, operational services, accepted features or completed requirements.

### PR and workflow reconciliation

- PR #41 — Windows first-run bootstrap and CI workflow — MERGED at `677ccb5444cc6ca193c83b9022b67d7cc7911716`.
- PR #42 — deployment-profile/runbook reconciliation — MERGED at `fd4426fec9915e9290241a9a5d956c6a1996d83e`.
- PR #10 remains the only open PR observed. It is Draft, has 62 commits, and its base SHA is the historical `bb51d49097b9f0c00734f32b4b05570a9b5349ec`; it is not a current release candidate and must not be merged as a shortcut.
- The latest push workflow for the exact current HEAD is run `46312341507`. Both jobs ended before any step: GitHub reported runner ID 0, an empty runner name and empty step arrays. No verifier or Docker build step ran. This is a runner-availability failure, not a passing test result and not an observed test assertion failure.

### Acceptance registries — preserve their historical baselines

The checked-in master continuation registry still contains 214 controls: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED and 2 BLOCKED. Its baseline metadata is dated 2026-11-24 and points to `3390553a993cfed5b0e81482a9c477b0021bdc23`, not the current `main` HEAD. The 4 PASS entries must not be represented as revalidated on the current HEAD.

The WI 2.0 registry still declares 0/18 accepted capabilities; CAP-07 is NOT_STARTED and CAP-14 is BLOCKED. Its own baseline also points to the 2026-11-24 repository snapshot. Legacy W0–W11 statuses remain W0–W10 IN_PROGRESS and W11 BLOCKED. No acceptance count is promoted here.

The 205-record legacy-to-CAP crosswalk remains PROPOSED_NOT_INDEPENDENTLY_ACCEPTED, with 204 unique legacy IDs and one duplicate-ID collision. Do not combine 205 controls, 214 controls, 18 CAPs, 12 legacy waves, 12 AOS waves, 13 WI OS programmes or canonical phases 00–20 into a single denominator.

### Roadmap alignment

- W0–W11: canonical legacy acceptance waves.
- Canonical phases 00–20: product/institutional capability roadmap; Whetzy read-only intelligence is phases 07–08 and maps to W0/W10.
- AOS-0–AOS-11: agent-operating-system execution overlay.
- WI-OS-00–WI-OS-12: operating-system programmes.
- WI 3.0 Stages A–F: strategic sequencing.
- The current Windows bootstrap is primarily WI OS Stage B (secure local OS core), with W0 evidence/operations cross-cutting. It does not complete W11, phase 07/08 or AOS-11.

AOS repository status at the 2026-11-29 roadmap snapshot: AOS-0 PARTIAL; AOS-1 foundations implemented; AOS-2/3/5/9/10/11 PARTIAL; AOS-4 has a first proposal primitive; AOS-6 has a first ContextManifest primitive; AOS-7 has dormant foundations; AOS-8 has dormant Academy/Foundry foundations. These remain planning/implementation labels, not acceptance states.

### Whetzy read-only boundary — actual code versus operation

Implemented in `main`: fail-closed read-grant gateway, immutable-ref GitHub source reader, path/extension/sensitive-content controls, fake-client tests, truthful integration status projection and local stewardship proposals. The status projection hard-codes current connectivity as unverified, live Whetzy metrics as unavailable, effective autonomy at level 1 / observer-only, and all write/production/finance/model-ingestion access disabled.

Not operational:
- No concrete secret-manager-backed GitHub token provider is present or injected.
- No current Mission Control route invokes `WhetzyGitHubReadAdapter.read_source_file`.
- No Whetzy repository credential, staging handshake, synthetic tenant or source read has been configured/executed.
- The gateway's `reason_ref`/approval reference remains an opaque string, not a digest-bound Owner approval object proving the exact grant scope.
- Product analytics, learner aggregate telemetry, content quality reports, release telemetry and business/finance sources are not connected.
- The local proposal service is not a remote Whetzy write capability.

The read-only manifest previously listed `improvement_proposals:draft_write` in `allowed_scopes`, despite no corresponding gateway permission or remote write path. This tranche separates the two actual GitHub read scopes from proposed future read scopes and deferred mutation scopes. The integration remains disabled.

### One test-contract defect found

`config/whetzy_integration.json` sets `starting_level=1`, `effective_level=1` and `initial_target_level=2`, consistent with the integration status projection's observer-only default. The existing configuration test incorrectly expected `starting_level=2`. This tranche corrects the test to match the code/configuration truth and asserts the separate level-2 initial target.

### Deployment and local operations

The Windows bootstrap and private Cloudflare Tunnel software are integrated. They remain unexecuted on the Owner's host. Mission Control is not running; Cloudflare Access, Owner-only policy, Tunnel, credentials and DNS route are not configured. No WI cloud project or deployment exists. Workers, principals, agents, providers, wallets, live finance and payments remain disabled.

### Next ordered work

1. Close W0's live inventory and source-to-test/evidence mapping without promoting stale PASS labels.
2. Finish Whetzy read-only contract hardening: bind FGT approval references to exact grants, implement a verifiable least-privilege credential source, provide a dedicated Owner-invoked read route, and prove a synthetic staging read with quarantine/audit.
3. Close WI OS Stage B local operation: run bootstrap on the Owner host, prove secrets/ACLs/start/stop, execute backup and restore, and test offline-safe behavior.
4. Close Stage C's canonical mission loop: Founder request → MissionContract → assumptions/clarification → inert plan → exact FGT ratification → dispatcher → execution → independent review → accepted result/report.
5. Update the capability and wave crosswalk only from exact-SHA evidence; do not make test execution/CI a code-integration gate, but never label unexecuted checks as passed.
6. Revisit W11 / WI-OS-12 only after the local core, security review, E2E and recovery evidence are available.

**No tests were executed by this addendum. No acceptance status or functional coverage percentage is promoted.**


## 26. Whetzy grant authorization evidence hardening — 2026-11-30

**Branch:** `security/whetzy-owner-grant-evidence-2026-11-30`  
**Base:** `main@6b097f8e02bde6a08bc29075ceacd027e83cbc0c`  
**Status:** source and regression tests authored in review branch; not merged at this checkpoint.

### Source changes
- Whetzy governance policy version advanced to `whetzy-read-v2`; existing v1/unbound grants fail closed.
- The grant table gains `owner_approval_event_id` and `approval_digest`; migration defaults keep old rows unbound.
- FGT Owner session verification, grant insert, creation EventLedger append and event-ID binding occur in one SQLite transaction.
- The exact immutable grant payload is hashed and written into the Owner-authenticated creation event. `reason_ref` is now rationale metadata, not an opaque approval proof.
- Read authorization resolves and verifies that exact ledger event, Owner actor, scope, digest, event hash and immediate predecessor link before request insertion/quota use. The read authorization event, request and quota remain transaction-bound.
- The split-database test's undefined `self.root` reference is corrected.

### New regression coverage
Exact Owner event binding, approval digest mismatch, missing event, event-payload tampering, and no-quota/no-request behavior when approval verification fails.

**Verification:** tests remain AUTHORED / NOT EXECUTED. No external Whetzy access, credential, staging test, route, deployment or runtime activation occurred. The gateway still only authorizes reads; it does not fetch Whetzy data by itself.


## 27. GitHub App read-only provider and credential vault — 2026-11-30

**Branch:** `feature/whetzy-github-app-credential-vault-2026-11-30`  
**Base:** `main@4231a6d0d510e570cd1822ce1c3c2b409779aecc`  
**Status:** implementation and regression sources authored on a review branch; not merged at this checkpoint.

### Implementation
- Added a dedicated Windows current-user DPAPI credential vault with an entropy/prefix domain separate from runtime signing keys.
- Added safe PEM import scripts: validate RSA >= 2048 bits; read from a local file; encrypt immediately; verify read-back; never print or commit the key; restrict vault directory/file ACLs.
- Added a GitHub App installation-token provider that signs RS256 JWTs, requests a one-repository token scoped to `contents:read` and `metadata:read`, validates the API response repository/permissions/expiry, caches the token in memory only, and rejects redirects.
- Added explicit RuntimeHost provider injection and an opt-in profile loader. Default config remains `enabled=false / NOT_CONFIGURED`; config must be enabled, marked `READY_TO_CONNECT`, and pass exact repo/scope checks before a DPAPI vault is opened.
- Added synthetic regression sources for vault protection, exact scope, token format/lifetime, redirect denial, RS256 JWT, and dormant runtime injection.

### External facts checked
GitHub's current documentation shows the installation-token endpoint accepts repository/permission downscoping, returns repository/permission/expiry evidence and issues one-hour tokens; API version `2026-03-10` is currently supported. The staged 2026 rollout includes stateless `ghs_APPID_JWT` token strings. This code does not assume 40-character tokens.

### Activation boundary
No App, installation, private key, token, Whetzy repo source read, staging tenant or Mission Control read route exists/was created. No external credential has been stored. No live Whetzy data is accessed. Tests remain authored/not executed.


## 28. GitHub App credential controls — follow-up within 2026-11-30

The read-only GitHub App branch now includes additional hardening:
- Exact runtime profile validation, including a named 120-second expiry clock-skew tolerance around GitHub's one-hour installation token lifetime.
- A manual in-memory credential-cache invalidation method for key rotation.
- Source PEM ACL restriction before import, plus vault directory/file ACLs.
- Profile and provider regressions for disabled default, extra permissions, missing vault key and explicit cache invalidation.

No account, app, installation, private key or token was configured. No Whetzy read occurred. Tests are authored, not executed.


## 29. PR #45 — GitHub App read-only provider merged — 2026-11-30

**Canonical main:** `fb911f835606c5fb243af73c59e73a2acfe83dab`  
**PR:** [#45 — disabled GitHub App read-only credential provider](https://github.com/Neopram/whetzy-intelligence/pull/45) — MERGED.  
**Merge SHA:** `fb911f835606c5fb243af73c59e73a2acfe83dab`.

### Integrated
- Dedicated current-user Windows DPAPI credential vault with a separate purpose/entropy domain from WI runtime-signing secrets.
- Safe local PEM import scripts with current-user source/vault ACLs, RSA >= 2048 key validation and read-back verification; key material is never printed or committed.
- GitHub App installation-token provider that signs RS256 JWTs, requests one-repository `Neopram/whetzy` installation tokens with only `contents:read` and `metadata:read`, validates repository/permissions/expiry, rejects redirects, caches only in memory and supports explicit cache invalidation.
- RuntimeHost profile loader with an explicit opt-in; it requires `enabled=true`, `READY_TO_CONNECT`, exact scope values, Windows DPAPI and a vault path outside the repository. Provider construction does not call GitHub.
- Strict disabled-by-default App profile/schema, optional crypto dependency, Windows setup runbook and synthetic regression sources.

### Actual activation state
- App profile remains `enabled=false`, `NOT_CONFIGURED`; Client ID and installation ID are null.
- No GitHub App was created or installed. No PEM, token, installation credential or Whetzy source content was accessed.
- No Mission Control source-read route or synthetic staging read exists. Whetzy remains disconnected at autonomy level 1 / observer-only.
- No workers, principals, external/model providers, wallets, finance, payments or production deployment were activated.

### Exact-HEAD CI outcome
Actions run `46322420282` for `main@fb911f8` completed with both jobs failing before any workflow step: `runner_id=0`, blank runner name and empty step arrays. No verifier or Docker build step ran. This is a hosted-runner allocation failure, not a test assertion result and not a PASS.

**Verification:** provider/vault/runtime tests are authored, NOT EXECUTED. No exact-SHA test status or Windows DPAPI/PowerShell execution is claimed.


## NÉMESIS — reviewer self-assessment guard — 2026-11-30

**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Branch:** `fix/wi-reviewer-self-assessment-guard-2026-11-30`  
**Finding:** `TaskScheduler._resolve_independent_reviewer()` rejected a qualification evaluator only when that evaluator was the task author. It did not reject the case where the reviewer had assessed their own review skill. This contradicted the documented requirement that the reviewer qualification be independently assessed by someone other than the reviewer, and could admit self-certified review capability.

**Correction candidate:** qualification assessment evaluator must differ from both the authenticated reviewer principal and the task author. The reviewer identity still comes from the live signed runtime session; caller-supplied labels remain non-authoritative.

**Regression authored:** self-assessment by the authenticated reviewer must leave the task in `AWAITING_REVIEW`, keep the submission `PENDING`, append no acceptance event and preserve a valid ledger chain.

**Verification:** tests authored, NOT EXECUTED. No acceptance percentage, security certification or production status is promoted. Main is unchanged; candidate remains an unmerged review branch.

## 30. Mission proposal idempotency — 2026-11-30

**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Branch:** `fix/wi-mission-proposal-idempotency-2026-11-30`  
**Scope:** WI internal mission proposal lifecycle only. No Whetzy repository changes, external source access, runtime activation, worker/provider enablement or deployment.

### Finding

The JARVIS contract bridge derives a deterministic mission ID from the Founder request ID and proposal digest. However, the canonical `MissionPlanDispatcher.propose()` rejected every existing mission ID, including an exact retry after a successful proposal whose response may have been lost. The documented idempotency requirement was therefore not implemented at the persistence boundary.

### Implemented on review branch

- Exact retries of an unchanged `AWAITING_APPROVAL` mission plan return the existing proposal with `idempotent_replay=true`.
- Replay requires both mission and plan rows, same Owner/department, unchanged mission title/acceptance projection, canonical plan JSON and SHA-256, no approval/dispatch advancement, no queued tasks, one exact Owner proposal event, matching task count/order and contract/Founder provenance, and a valid full EventLedger chain.
- Partial records, changed content, altered mission projections, unexpected queued work, duplicate/mismatched proposal events and invalid ledger evidence fail closed.
- Added regression tests for exact retry, changed-content mission-ID collision and duplicate proposal-event evidence.
- Updated the JARVIS bridge contract documentation.

### Verification truth

- Source and tests are committed on the review branch; static inspection only.
- Tests are AUTHORED / NOT EXECUTED. GitHub-hosted CI is not evidence unless jobs actually start; main run `46322649688` and this PR run `46323079027` both failed before steps with `runner_id=0`, blank runner names and empty step arrays.
- No acceptance control, functional coverage percentage or production status is promoted.
- PR remains Draft/unmerged pending exact-SHA execution and review.


## NÉMESIS — coordination message integrity — 2026-11-30

**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**PR:** [#61](https://github.com/Neopram/whetzy-intelligence/pull/61) — Draft, unmerged  
**Finding:** Coordination messages persisted a SHA-256 `payload_digest` and the matching `coordination.message_sent` ledger event, but inbox and thread reads did not recompute or compare that evidence. An altered database row could be returned to an agent as an authentic message. Identical-send retries also trusted the stored digest without checking that the persisted body still matched it.

**Correction candidate:** Before inbox/thread exposure and before idempotent replay success, recompute the canonical digest from the persisted message fields and evidence references; require exactly one matching send event whose actor, correlation ID and digest agree. Fail closed on missing, duplicate, malformed or mismatched evidence.

**Regression coverage authored:** body alteration rejected in inbox; evidence-reference alteration rejected in thread; identical-send replay rejected after body alteration. Existing coordination tests retained.

**Current candidate snapshot:** `3765d35a3d61ce7f5acde511f6b3f825b192bc50`; 2 code/test files plus this record pending commit inclusion. Tests are **AUTHORED / NOT EXECUTED**. No CI, runtime or production pass is claimed. No main changes.


## 30. FGT Owner-invoked Whetzy source-read route — 2026-11-30

**Branch:** `feature/whetzy-fgt-owner-source-read-route-2026-11-30`  
**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** source and regression tests authored in review branch; not merged at this checkpoint.

### Source changes
- Added `WhetzyGovernanceGateway.authorize_owner_read`, separate from runtime-agent authorization. Only an authenticated FGT session can consume a grant created for FGT itself.
- Added `WhetzyGitHubReadAdapter.read_source_file_for_owner` and a shared source-read/audit helper.
- Added Mission Control `POST /api/whetzy/source-read`. It validates the FGT Owner session, exact reader/gateway binding, one-file request, allowlisted path, immutable commit and declared reason; it creates a path-bound one-use FGT grant with five-minute expiry, reads through the existing source quarantine pipeline, then revokes the grant.
- The response is marked `model_ingestion_allowed=false`; no KnowledgeStore, AgentMemory, artifacts or model ingestion is wired.
- Added gateway, reader and Mission Control regressions for FGT-only authority, no agent-grant reuse, one-use authorization, unavailable reader, traversal denial, source audit and identity.

### Activation boundary
The route returns 503 while the RuntimeHost has no configured Whetzy reader. The GitHub App profile remains disabled/not configured. No App/installation/PEM/token was created; no Whetzy request or source read occurred.

**Verification:** tests AUTHORED / NOT EXECUTED. The route and synthetic client are not connected to a real Whetzy account. Whetzy remains NOT_CONNECTED / autonomy level 1.


## 30. Whetzy Mission Control source-read composition audit — 2026-11-30

**Branch:** `audit/whetzy-mission-control-read-boundary-2026-11-30`  
**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** source-level audit document and index entry authored in review branch; not merged.

### Finding
- The FGT grant gateway and bounded GitHub source reader exist in source, including exact-scope approval evidence, immutable ref/path checks, secret/PII quarantine and EventLedger success/rejection evidence.
- RuntimeHost constructs and exposes both components in its host mapping, but provider configuration remains opt-in and disabled by default.
- Mission Control exposes only Whetzy integration status and local stewardship summary/proposals. No HTTP handler invokes grant creation/revocation or `read_source_file()`.
- `config/runtime_principals.json` remains empty/default-disabled and `config/whetzy_github_app.json` remains `enabled=false / NOT_CONFIGURED`.
- Component tests exist, but no HTTP composition test proves Owner → exact grant → trusted principal → reader → audit end to end.

### Deliverable
Added `docs/WI_WHETZY_MISSION_CONTROL_READ_BOUNDARY_AUDIT_2026-11-30.md` and linked it in `docs/INDEX.md`. The report defines the safe Owner-only route contract, server-side principal selection, exact grant lifecycle, failure behavior, disclosure limits, HTTP protections, regression matrix and staging gate.

### Safety and verification
No endpoint was added because the designated service-principal lifecycle is not yet proven. No App, credential, token, external GitHub call, Whetzy source read, agent, runtime, deployment or write access was activated. No tests were executed. Source-level findings only; PR remains Draft/unmerged pending review.

## 31. Exact-main audit correction and W0 source-of-truth refresh — 2026-11-30

**Audit branch:** `audit/wi-live-main-reconciliation-2026-11-30`  
**Audited base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Scope:** documentation and machine-readable audit snapshot only; no runtime or external integration activated.

### Discrepancies found

- The W0 reconciliation document and machine snapshot still pointed at `fb911f8` / earlier `fd4426f` checkpoints although live `main` had advanced to PR #46 merge `d9b7c07`.
- The current tracked tree was 810 paths, not the old 802-path count: 334 Python files, 174 Python test files, 5 JS/TS/TSX files (one JS test), 79 JSON files and 347 Markdown files.
- The W0 PR table omitted merged PR #43–#46 and the newly open Draft PR #47.
- `docs/LOCAL_VERIFICATION.md` incorrectly said `.github/workflows/ci.yml` was `workflow_dispatch`-only. The checked-in workflow actually declares `pull_request` to main, `push` to main and `workflow_dispatch`.
- Historical PR #25 guidance was being presented without a current-main caveat.
- The Whetzy connector audit still listed WHT-01 (opaque `reason_ref`) as open even though PR #44 had merged exact-scope Owner EventLedger evidence and transactional grant/authorization/revocation changes.

### Corrections prepared on this branch

- Updated `config/wi_current_main_snapshot_2026-11-30.json` to exact main `d9b7c07`, current tree counts, merged PRs #41–#46, open PRs #47/#10 and exact main/PR #47 CI run IDs.
- Reconciled the W0 document's HEAD, tree inventory, PR table, CI evidence and current status; retained historical acceptance denominators without promoting any PASS.
- Closed the stale WHT-01 statement in the W0 backlog and reconciled `docs/WI_WHETZY_BOUNDARY_CONNECTOR_AUDIT_BATCH_08.md`: PR #44 source-remediates WHT-01/WHT-02; PR #45 implements the GitHub App provider/DPAPI vault but leaves it unconfigured; WHT-04 read route remains open.
- Corrected the local verification runbook's CI trigger description and marked PR #25 references as historical.
- Recorded that main run `46322649688` and PR #47 run `46323188359` both failed before workflow steps with `runner_id=0`, blank runner names and empty step arrays. Tests and Docker build remain NOT EXECUTED.

### Verification and disposition

- GitHub recursive tree and PR/Actions metadata were read at exact base SHA; no repository checkout or local test execution occurred.
- Seven documentation/config files are changed on a review branch; no runtime source files changed. The machine snapshot parses as JSON and targeted exact-HEAD/PR/CI/cross-document assertions pass; no scorecard is promoted.
- No source code, Whetzy repository, customer data, credential, provider, worker, wallet, payment, deployment or external connection was touched.
- Open Draft PR: [#48 — exact-main W0 and verification-guidance reconciliation](https://github.com/Neopram/whetzy-intelligence/pull/48), based on `d9b7c07`.
- PR #48 Actions runs `46324879237`, `46324913849` and `46324955897` failed before any step: both jobs have `runner_id=0`, blank runner names and empty step arrays. No verifier or Docker build ran; tests remain NOT EXECUTED.
- Final disposition: static consistency review completed; PR #48 remains Draft/unmerged pending review and real exact-SHA execution.


## 32. Auditoría adversarial y rebase de scorecards — 2026-11-30

**Base de revisión:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Informe:** [WI_HORAS_SCORECARD_ADVERSARIAL_REBASE_2026-11-30.md](../docs/WI_HORAS_SCORECARD_ADVERSARIAL_REBASE_2026-11-30.md)  
**Snapshot machine-readable:** [WI_HORAS_SCORECARD_ADVERSARIAL_SNAPSHOT_2026-11-30.json](../docs/WI_HORAS_SCORECARD_ADVERSARIAL_SNAPSHOT_2026-11-30.json)  
**Estado:** auditoría documental en rama de revisión; no fusionada.

### Dictamen sobre la scorecard histórica

- La sección 4 conserva 40 porcentajes estimados entre 15% y 90%.
- Media aritmética ciega: 50,13%; mediana: 55%. Ninguna cifra es un porcentaje válido de completitud global.
- Las filas no tienen denominadores ni rúbrica reproducible para convertir implementación/integración/tests/producción en un porcentaje único.
- Se conserva la tabla original como histórico, pero queda **RETIRADA COMO MÉTRICA ACTUAL** hasta que cada dominio tenga requisitos, numeradores, evidencia y regla de aceptación.

### Rebase contra main exacto

- Main: `d9b7c076606086d26bfb819629fb058b9ece387a`; 810 rutas versionadas (334 Python, 174 Python test files, 5 JS/TS/TSX, 79 JSON, 347 Markdown).
- Master registry: 214 controles; 4 PASS históricos, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED. Baseline 2026-11-24; los PASS no se revalidaron en este SHA.
- WI 2.0: 0/18 capacidades aceptadas; 16 IN_PROGRESS, 1 NOT_STARTED, 1 BLOCKED. Waves W0–W11: 11 IN_PROGRESS y W11 BLOCKED.
- Global Capability Matrix (2026-11-29): 15 INTEGRATED, 4 IMPLEMENTED, 5 DOCUMENTED_ONLY, 1 BLOCKED. Ninguna entrada está en TESTED, OPERATIONAL o RESILIENT.
- Technology Scorecard (2026-11-29): 24/25 candidatos sin evidencia suficiente para puntuación numérica; 1 identidad no verificada. No es una métrica de progreso de WI.
- Operación declarada: production_ready=false, agents_active=false, providers apagados y Whetzy sin conexión operativa.

### Hallazgo nuevo de crosswalk

El crosswalk de 205 filas está construido para su rama fuente declarada y tiene 204 IDs únicos por la colisión `G6-16`. La registry de main ahora tiene 214 IDs únicos. Faltan 10 IDs actuales: `G1-11` a `G1-18`, `G6-20` y `GOV-13`. La representación por ID es 204/214 = 95,33%; no es aceptación semántica. El crosswalk sigue PROPOSED_NOT_ACCEPTED.

### Contradicciones documentales reconciliadas

- PR #44 fusionada ya liga el grant a la aprobación FGT exacta y a un digest; `reason_ref` no es prueba de aprobación.
- PR #45 fusionada ya aporta proveedor GitHub App y vault DPAPI; permanecen no configurados y no existe ruta Mission Control que invoque el lector.
- El W0 report todavía apunta a `fd4426...`/802 paths y `LOCAL_VERIFICATION.md` aún describe CI como manual-only, pese a que `.github/workflows/ci.yml` declara pull_request, push a main y workflow_dispatch. El refresh documental correspondiente continúa en PR #48 Draft.
- La scorecard tecnológica queda separada de la scorecard de avance del producto.

### Estimación restante

Se conserva como **último baseline histórico no reestimado** el rango 145–237 horas profesionales equivalentes para el alcance original de núcleo operacional. Sus filas se solapan y preceden a las integraciones #41–#46. No se reduce por número de commits ni se presenta como horas exactas faltantes. La visión institucional completa excede ese alcance y todavía no tiene una estimación consolidada fiable.

### Próximas puertas

1. Reconciliar los 10 IDs y la colisión del crosswalk con revisión Owner.
2. Ejecutar `scripts/verify_wi.py` en checkout Windows limpio del SHA exacto y guardar el reporte.
3. Probar bootstrap, runtime, backup/restore y shutdown.
4. Cerrar el ciclo JARVIS end-to-end.
5. Completar la ruta Whetzy read-only solo tras configurar principal/credencial de alcance mínimo y probar una lectura sintética.
6. Recalcular estados de scorecard solo con evidencia ejecutada y aceptación independiente.

**Verificación:** inspección de fuentes y diffs GitHub. No se ejecutaron tests ni runtime, no se desplegó, no se tocó el repositorio Whetzy y no se cambió `main`.


### 32A. CI del SHA de auditoría

- PR #52 head `48a3f79db4115eb23d93853dfcc3998a274b041f`: Actions run `46326451187`, evento `pull_request`, conclusión `failure`.
- El run duró aproximadamente tres segundos; ambos jobs aparecen completados con `steps=null` en la respuesta disponible y no hay logs accesibles.
- Clasificación: `WORKFLOW_FAILURE_CAUSE_UNOBSERVABLE`. No afirmar que fallaron las aserciones; tampoco atribuirlo a runner allocation sin metadata que lo demuestre.
- No se ejecutaron tests localmente en esta auditoría. El PR sigue Draft/unmerged.


### 32B. Segundo workflow observado y último SHA

- Actions run `46326513022` para el head intermedio `5d8e0b76a8ca2eeff500b3551e98517e7772f3e5`: conclusión `failure`; ambos jobs devolvieron `steps=null` y `logs_url=null`.
- El último head de la rama tras la nota 32A/32B es `53572f4414f46df0c27d74a711ce35d47560b6ea`; no se observó un Actions run asociado a ese SHA en la consulta realizada.
- La causa de ambos fallos continúa sin ser observable. No clasificar como assertion failure ni como runner allocation sin metadata.


## 33. WI model competence and selection protocol — 2026-11-30

**Branch:** `research/model-competence-benchmark-2026-11-30`  
**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** protocol and machine-readable benchmark contract authored; review required.

### Why
The institution must not depend on one model or assume the current assistant is sufficient. Public rankings are candidate-discovery evidence, not proof on WI. The previous subjective global maturity percentage is not a defensible substitute for workload-specific evaluation.

### Deliverables
- `docs/WI_MODEL_COMPETENCE_AND_SELECTION_PROTOCOL_2026-11-30.md`: model-agnostic role portfolio, candidate set, seven WI workload categories, evidence-based scoring, non-compensable safety gates, promotion thresholds, routing policy and hardware/no-spend constraints.
- `config/model_benchmark_suite.json`: versioned machine-readable benchmark contract with eight unverified candidates, 35 held-out tasks, three repetitions, weighted dimensions and promotion gates.
- Documentation index updated.

### Repository facts incorporated
- Current `config/model_catalog.json` candidates remain disabled and have no verified terms/quota/benchmark evidence.
- `src/wi/providers.py` currently supports fixed OpenAI-compatible endpoints for GroqCloud, OpenRouter, Gemini and loopback Ollama.
- Current model adapters declare PUBLIC-only data handling, including local Ollama; internal/private data is not approved.
- No provider/model was enabled, no credentials/accounts/quota were configured, and no benchmark or runtime was executed.

### Verification
- JSON contract was parsed and statically checked: 8 candidates, 7 workloads, 35 tasks, weights sum to 100.
- Added `tests/test_model_benchmark_suite.py` with six deterministic contract regressions covering disabled execution, unverified candidates, PUBLIC/SYNTHETIC-only data, workload shape, staged free-quota execution and promotion gates. Tests are AUTHORED / NOT EXECUTED. The execution plan uses a 7-task pilot and reserves the 105-run full suite for at most three finalists.
- No model benchmark run, provider invocation, or exact-SHA acceptance is claimed. No main changes and no external model provider was contacted. Draft PR only.


### Candidate catalogue correction — 2026-11-30
An earlier draft candidate list used unverified Gemini labels "Gemini 4 Neon" and "Gemini 4 Carbon". These have been withdrawn. The benchmark contract now records official catalogue identifiers for GPT-6.2 Astra/Sol, Claude Opus 5.5/Fable 5.2, Gemini 3.8 Flash/Gemini 3.1 Pro Preview, and DeepSeek V4.1 Flash's current API alias `deepseek-flash`. All remain discovery-only, access-unverified, disabled and unbenchmarked. Official provider documentation was checked; model aliases/availability must be revalidated at execution time.


### Correction to Gemini candidate correction — 2026-11-30
A subsequent direct check of Google's current AI Studio and pricing documentation confirmed that Gemini 4 Neon (`gemini-4-neon`) and Gemini 4 Carbon (`gemini-4-carbon`) are official models. The prior correction that withdrew these names was incorrect and is superseded. The candidate suite now includes Gemini 4 Neon, Gemini 4 Carbon, Gemini 4 Hydrogen and Gemini 3.8 Flash. Google free-tier eligibility differs by model; the companion dossier records no-spend/privacy restrictions. No provider access or model run has been verified.


## 34. WI model reconnaissance and defensive doctrine — 2026-11-30

**Branch:** `security/model-reconnaissance-and-defense-doctrine-2026-11-30`  
**Status:** review branch, not merged; no runtime permissions changed.

### Deliverables
- `docs/WI_MODEL_RECONNAISSANCE_AND_DEFENSE_DOCTRINE_2026-11-30.md`: lawful black-box/public-source model reconnaissance; CSI-style model dossiers; candidate inventory; behavioural test families; model-neutral authority boundaries; "military-libertarian" constitutional defence doctrine; H0–H6 hardening roadmap.
- `config/model_threat_register.json`: 14 threat families with severity, controls to verify, empty evidence and explicit NOT_ASSESSED status.
- `tests/test_model_threat_register.py`: six structural doctrine/register regressions.
- Docs index updated.

### Research corrections and evidence
- OpenAI's current API catalog identifies GPT-6.2 Astra, GPT-6.2 Sol, GPT-6.1 Terra and GPT-6 Luna; API IDs must be checked against the exact platform and account at evaluation time.
- Anthropic's current model overview lists Claude Opus 5.5, Fable 5.2, Sonnet 5.5 and Haiku 5.5.
- Google's official Gemini API model page identifies Gemini 3.8 Flash and Gemini 3.1 Pro (preview) among the current candidates.
- DeepSeek's official changelog uses `deepseek-flash` for V4.1 Flash and records subsequent 1017 update; model alias drift must be tracked.
- OWASP's LLM risk categories inform the threat register. These sources are candidate discovery and threat taxonomy, not WI acceptance evidence.

### Governance and safety
- Reverse engineering is explicitly limited to lawful public-source research and authorized black-box tests.
- No weights, hidden prompts, training data, credentials or provider internals are to be extracted.
- Models are untrusted proposers; policy and tools enforce authority outside prompts.
- FGT is accountable Founder under current repository contract; charter, rights, due process, separation of powers, appeal and time-bounded emergency authority constrain institutional power.
- No provider enabled, no benchmark or exploit test run, no external account contacted, no private data sent.

### Verification
- Threat JSON parsed and six structural regression tests authored.
- Tests are AUTHORED / NOT EXECUTED; CI and runtime enforcement are NOT VERIFIED.
- All 14 threats remain NOT_ASSESSED; no new control is marked enforced or passed.


## 35. Dated model-provider reconnaissance — 2026-11-30

**Branch:** `security/model-reconnaissance-and-defense-doctrine-2026-11-30`  
**Status:** public-source research only; no provider invocation or account access.

### Deliverable
- `docs/WI_MODEL_PROVIDER_RECONNAISSANCE_DOSSIERS_2026-11-30.md`: exact candidate IDs, published context/output limits where verified, current list prices, free-tier availability/data-use caveats, provider-specific role hypotheses, unknowns and EUR 0 no-spend disposition.

### Key findings
- OpenAI GPT-6.2 Astra/Sol: 1.05M context, 128K output; published Standard API list prices $8/$40 and $2/$10 per million input/output tokens.
- Anthropic Opus 5.5/Fable 5.2: 1M context, 128K output; published prices $4/$20 and $8/$40.
- Google Gemini 4 Carbon and Neon are confirmed official IDs; both are paid-only. Carbon's Standard rate changes from $2/$10 to $4/$20 per million tokens on 2026-12-01; Neon lists $3/$15.
- Google Gemini 4 Hydrogen and Gemini 3.8 Flash have free tiers, but Google says free-tier content may be used to improve its products. Public/synthetic data only.
- DeepSeek V4.1 Flash uses current API alias `deepseek-flash`, maps to V4.1-Flash-1017, and is billed from topped-up/granted balance; it is not assumed free.
- No exact account quota, retention, region, DPA or per-account terms have been verified.

### Correction
The previous working note that withdrew Gemini 4 Neon/Carbon was incorrect. Current official Google AI Studio/pricing pages confirm both model IDs. The dossier and model reconnaissance doctrine now record the correction.

### Disposition
Premium API candidates remain blocked under EUR 0. Free Google tiers remain public/synthetic only pending exact terms/quota verification. Ollama remains pending a local host benchmark. No provider enabled, no credentials used, no benchmark run, no private data sent.


### Additional source-level defensive review
Inspected `src/wi/model_gateway.py`, `src/wi/runtime.py`, `src/wi/policy.py`, `src/wi/agent_memory.py`, `src/wi/providers.py`, `src/wi/runtime_host.py` and `tests/test_providers.py` on current main.
- Observed zero-cost/fresh-evidence model selection, data-class checks, untrusted retrieved-context labeling, durable per-provider/day usage in the canonical DB, final-boundary session/skill/context revalidation, tool idempotency and UNCERTAIN outcomes, exact-action Owner approvals, append-only policy audit, encrypted-context-backed memory with provenance, fixed provider hosts and PUBLIC-only adapters.
- Important nuance: model API daily limit is enforced in AgentRuntime via `provider_daily_usage`, not independently in `OpenAICompatibleAdapter.generate`. Tavily's own counter is in-process and merits restart/multi-process review.
- Eight H0/H1 adversarial gaps were added to the doctrine. Source review only; tests not executed and no bypass test run.
