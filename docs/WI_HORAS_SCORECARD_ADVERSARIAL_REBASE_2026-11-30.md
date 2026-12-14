# Auditoría adversarial de Horas/trabajo y scorecards — 2026-11-30

**Repositorio:** `Neopram/whetzy-intelligence`  
**SHA exacto de `main`:** `d9b7c076606086d26bfb819629fb058b9ece387a`  
**Modo:** inspección read-only de `main`; entregables documentales en rama de revisión.  
**No se ejecutaron tests localmente ni se inició RuntimeHost. Los workflows PR runs 46326451187 y 46326513022 terminaron en failure; ambos jobs de cada run devolvieron steps=null y no hay logs accesibles, por lo que la causa no puede clasificarse. No se observó un run para el último SHA de esta rama.**

## 1. Dictamen ejecutivo

La scorecard de 40 dominios de `Horas/trabajo.md` fue útil como estimación de cobertura en el corte original, pero **ya no es una métrica defendible del estado actual de WI**.

El documento registra 40 porcentajes entre 15% y 90%. Una media aritmética ciega sería 50,13% y la mediana 55%, pero no deben publicarse como avance global: cada fila carece de denominador reproducible, no define una rúbrica que permita reconstruir el porcentaje y mezcla implementación, integración, verificación y producción. El propio documento prohíbe un promedio global. El cálculo se incluye aquí únicamente para demostrar lo fácil que sería producir una cifra engañosa.

La conclusión más honesta no es «WI está al 50%». Es:

- Existe una base de software amplia y sustancial: 810 rutas versionadas en el árbol actual.
- Hay implementación e integración real en muchas áreas, pero la cobertura varía mucho.
- La aceptación formal de WI 2.0 continúa en **0 de 18 capacidades aceptadas** en su registry.
- La verificación exact-SHA sigue sin demostración en esta auditoría.
- El runtime, los agentes, los proveedores y la integración Whetzy permanecen desactivados o sin configurar.
- WI no está certificada como institución operacional ni lista para producción.

La nueva fuente de estado propuesta es el snapshot medible incluido con este informe. No añade un porcentaje agregado. Separa inventario, implementación/wiring, aceptación, pruebas y operación.

## 2. Qué estaba mal o desactualizado

### F-01 — La scorecard de 40 porcentajes no tiene método reproducible

**Fuente:** `Horas/trabajo.md`, sección 4, filas 139–180; blob `b44c25b7b15416b50fab204db3c3c8c1411f2699`.

- 40 dominios puntuados entre 15% y 90%.
- Media aritmética diagnóstica: 50,13%.
- Mediana: 55%.
- No existe, por fila, un denominador de requisitos, una regla de ponderación ni un enlace a controles aceptados que permita recalcular el valor.
- Las columnas de implementación, integración, tests/verificación y producción son cualitativas, mientras el porcentaje no dice qué combinación las genera.
- Los valores se describen correctamente como estimaciones, no como aceptación. Sin embargo, la documentación posterior no los rebasó tras las integraciones de PR #41–#46.

**Disposición:** conservar la tabla como snapshot histórico, no como métrica activa. No modificarla retroactivamente ni sustituir sus cifras por estimaciones nuevas sin denominador. Usar estados independientes por dimensión.

### F-02 — La cabecera y el corte principal de Horas/trabajo están atrasados

`Horas/trabajo.md` conserva como base inicial `9365ade...`; la sección 25 cita `fd4426...` y un inventario de 802 rutas. El `main` consultado ahora es `d9b7c076...`, con 810 rutas:

| Inventario de main | Conteo |
|---|---:|
| Rutas versionadas | 810 |
| Archivos Python | 334 |
| Archivos Python de tests | 174 |
| JS/TS/TSX | 5 |
| JSON | 79 |
| Markdown | 347 |

Los conteos son inventario, no pruebas pasadas ni capacidades terminadas.

La reconciliación de PR también avanzó: PR #41–#46 están integradas; PR #47–#50 son propuestas Draft abiertas sobre el SHA actual. PR #10 continúa como una pila histórica Draft con base antigua y no es una ruta de release válida.

### F-03 — Las afirmaciones antiguas sobre el conector Whetzy quedaron parcialmente obsoletas

La sección 25 decía que el motivo de aprobación era una referencia opaca y que no existía proveedor concreto de credenciales. Eso describía un estado previo.

La fuente actual sí contiene:
- PR #44 fusionada: aprobación FGT exacta vinculada a un evento EventLedger y digest del scope del grant; `reason_ref` es justificación, no prueba de aprobación.
- PR #45 fusionada: proveedor GitHub App limitado a `contents:read` y `metadata:read`, vault DPAPI de usuario y opt-in explícito.
- RuntimeHost construye el gateway y el lector si se inyectan las dependencias.

Pero la integración sigue **no operativa**:
- `config/whetzy_github_app.json` continúa `enabled=false / NOT_CONFIGURED`.
- `config/runtime_principals.json` está vacío y desactivado por defecto.
- Mission Control no expone una ruta que invoque `read_source_file()`.
- No hay lectura sintética ni conectividad actual verificada.

Es incorrecto decir que no hay proveedor en el código; también sería incorrecto decir que Whetzy está conectado.

### F-04 — El crosswalk se quedó en una versión histórica de la registry

El crosswalk declara su fuente de forma explícita: rama `feature/master-continuation-execution-program`, con 205 registros y 204 IDs únicos. Esa rama efectivamente contiene 205 registros y la colisión `G6-16`; el crosswalk es consistente con su fuente declarada.

Pero la registry de `main` hoy tiene 214 IDs únicos. Diez IDs actuales no aparecen en el crosswalk:

| ID | Requisito resumido | Estado en main |
|---|---|---|
| G1-11 | Model routing por capacidad, privacidad, calidad y coste | IN_PROGRESS |
| G1-12 | Fallback multi-provider acotado y resultado DEFERRED determinista | IN_PROGRESS |
| G1-13 | Cuotas durables por institución/departamento/agente/proyecto/proveedor | IN_PROGRESS |
| G1-14 | Reserva de inferencia de emergencia y scheduling dual | IN_PROGRESS |
| G1-15 | Ledger de uso por agente/departamento/proveedor/modelo | IN_PROGRESS |
| G1-16 | Vault de proveedores, health refresh y Mission Control | BLOCKED |
| G1-17 | E2E de proveedores, restart, concurrencia y seguridad | BLOCKED |
| G1-18 | Browser E2E de gestión de proveedores y workload | NOT_STARTED |
| G6-20 | Identidad, legalidad, jurisdicción, privacidad y capacidades de proveedores externos | IN_PROGRESS |
| GOV-13 | Ratificación FGT temporal, revocable y ligada al objetivo | IN_PROGRESS |

La cobertura por identificador es 204/214 = 95,33%, pero **no** significa que el 95,33% de los requisitos esté semánticamente mapeado o aceptado. El crosswalk sigue `PROPOSED_CROSSWALK_NOT_ACCEPTED`; hay que añadir esos diez IDs y resolver la colisión sin borrar historia.

### F-05 — La registry de aceptación no puede tratarse como estado actual verificado

| Registro | Estado registrado | Limitación |
|---|---|---|
| Master Continuation | 214: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED | Baseline 2026-11-24; los 4 PASS no han sido revalidados sobre el main actual |
| WI 2.0 | 0/18 capacidades aceptadas; 16 IN_PROGRESS, 1 NOT_STARTED, 1 BLOCKED | Baseline 2026-11-24 en commit anterior |
| Waves W0–W11 | 11 IN_PROGRESS, 1 BLOCKED | Ninguna wave cerrada |
| Crosswalk | 205 filas, 204 IDs únicos | Propuesto, no aceptado; diez IDs actuales ausentes |

El 4/214 histórico equivale a 1,87% de etiquetas PASS del registry. No equivale al porcentaje de código implementado. El 0/18 tampoco significa que no haya código: significa que no hay capacidades formalmente aceptadas según ese registry.

### F-06 — La matriz de capacidades sí da estados útiles, pero no es aceptación

La matriz global del 29 de noviembre contiene 25 entradas:

| Estado | Cantidad | Proporción del inventario de matriz |
|---|---:|---:|
| INTEGRATED | 15 | 60% |
| IMPLEMENTED | 4 | 16% |
| DOCUMENTED_ONLY | 5 | 20% |
| BLOCKED | 1 | 4% |
| TESTED / OPERATIONAL / RESILIENT | 0 | 0% |

Este reparto es **una distribución de estados de la matriz**, no una métrica de completitud del producto. La matriz es del 29 de noviembre, sus propias notas dejan tests y pruebas operativas pendientes, y no se promovió ningún estado durante esta auditoría.

### F-07 — La scorecard tecnológica no mide progreso de WI

`docs/WI_TECHNOLOGY_SCORECARD_2026-11-29.json` contiene 25 candidatos externos: 24 `INSUFFICIENT_EVIDENCE_FOR_NUMERIC_SCORE` y uno `IDENTITY_UNVERIFIED`. No hay puntuaciones ponderadas numéricas.

Esto es correcto: antes de recomendar dependencias hacen falta identidad y SHA fijados, revisión de código/tests, SBOM/advisories, alcance completo de licencia, benchmark y prueba de adaptador. No mezclar esta scorecard de proveedores tecnológicos con el avance del producto.

### F-08 — Los documentos de operación tienen contradicciones con el workflow real

`.github/workflows/ci.yml` declara tres disparadores: `pull_request`, `push` a `main` y `workflow_dispatch`. `docs/LOCAL_VERIFICATION.md` aún describe el workflow como manual-only. La corrección documental está preparada en PR #48, pero no está en main.

También `docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md` todavía identifica `fd4426...` y el inventario de 802 rutas; el refresh a `d9b7c076...` forma parte de PR #48, pendiente de merge.

## 3. Scorecard sustituta: medir estados, no adivinar porcentajes

Esta auditoría recomienda mantener cinco ejes separados:

| Eje | Evidencia actual | Qué falta para subir de estado |
|---|---|---|
| Implementación / wiring | 15 integrated, 4 implemented, 5 documented-only, 1 blocked en la matriz 2026-11-29 | Revisión de código por SHA y composición completa de cada capability |
| Aceptación formal | 0/18 CAP accepted; 4/214 PASS históricos | Reconciliar requisitos y pruebas, evaluación independiente y actualizar el registry |
| Verificación | Tests authored en varias áreas; ningún test ejecutado en esta auditoría | Ejecutar `scripts/verify_wi.py` en checkout limpio del SHA exacto y conservar el reporte |
| Operación / resiliencia | Host PREPARED_NOT_STARTED; principals/providers apagados; producción false | Windows bootstrap, host/worker lifecycle, E2E, crash/restart, backup/restore y smoke |
| Autoridad / seguridad | Guardrails, grants y límites existen en fuente | Pruebas adversariales, rutas, aislamiento, revisión independiente y evidencia de revocación/recuperación |

No se calcula media ni “porcentaje global”. Un módulo integrado que no ha sido ejecutado no puede compensar una ruta crítica sin autorización, ni una interfaz terminada puede compensar que el runtime esté dormido.

## 4. Cuánto falta y para qué

La última estimación profesional documentada en `Horas/trabajo.md`, sección 5, es **145–237 horas equivalentes** para el alcance original de núcleo operacional. Sus partidas se solapan y se redactaron antes de las últimas integraciones; por tanto, se conserva como baseline histórico, **no** como contador exacto de horas que faltan hoy. No hay evidencia suficiente para reducirla automáticamente por los commits posteriores.

El alcance operativo principal debe cerrar estos frentes:

| Prioridad | Frente | Evidencia de salida exigida |
|---|---|---|
| P0 | Baseline W0 y verificación exact-SHA | Inventario, registry y crosswalk reconciliados; verifier completo con SHA, entorno, salida y exit code |
| P0 | Núcleo local seguro / Stage B | Bootstrap Windows ejecutado, secretos/ACLs comprobados, start/stop, offline-safe y backup/restore probado |
| P0 | JARVIS / Stage C | Founder request → MissionContract → plan inerte → aprobación FGT → dispatch → ejecución cualificada → revisión independiente → artefacto aceptado → reporte |
| P0 | Seguridad de Mission Control | Matriz anónimo/Agent/Owner, rutas GET/POST, schema, side effects, CSRF/Origin, errores, E2E y recuperación |
| P1 | Whetzy read-only | Principal de servicio específico, App de solo lectura configurada por Owner, ruta Owner estrecha, synthetic read y audit trail |
| P1 | Memoria / GDI / Academy | Fuentes autorizadas, ACL/compartimentos, retención/recovery, evaluación independiente y principal cualificado |
| P1 | Headquarters | Browser E2E, accesibilidad, eventos auténticos y separación clara de proyección/demo frente a presencia real |
| P1 | Business / AQIL / finanzas | Fuentes y licencias comprobadas, backtests reproducibles, reconciliación y resultados medidos; paper-first |

Las acciones que necesitan al Founder y su ordenador no se pueden completar desde una auditoría remota: ejecutar el verifier y bootstrap en Windows, probar restore, crear/configurar la GitHub App, almacenar la clave en DPAPI y configurar Cloudflare Access/DNS cuando se decida usar acceso remoto. Son gates operativos, no código que deba fingirse terminado.

La visión institucional completa —incluyendo marketplace, economía de agentes, capital intelligence y nuevas divisiones— no tiene aún una estimación consolidada defendible. El baseline de 145–237 h **no la incluye**.

## 5. Qué no debe contarse como trabajo restante de implementación

No son defectos que deban “activarse” indiscriminadamente:
- Wallet custody, signing, live trading, token issuance y money movement están deliberadamente apagados.
- Providers/modelos externos permanecen opt-in; el presupuesto inicial sigue siendo cero.
- Whetzy debe seguir en compartimento aislado y solo lectura hasta que se apruebe y verifique un contrato específico.
- El documento histórico `docs/archive/PR4_100_PERCENT_INSTITUTIONAL_COMPLETION.md` se identifica correctamente como archivo histórico y programa de trabajo, no evidencia de que WI estuviera al 100%.

## 6. Próximo orden de ejecución

1. Fusionar/revisar los documentos de snapshot W0 solo después de comprobar el diff y resolver duplicidades con este informe.
2. Actualizar el crosswalk para los diez IDs ausentes y decidir una resolución Owner-reviewed para `G6-16`.
3. Congelar el SHA actual y ejecutar el verifier local en Windows; no reusar resultados de otro SHA.
4. Actualizar la scorecard de estados desde resultados, nunca desde cantidad de archivos, commits o tests escritos.
5. Cerrar primero el circuito JARVIS y el core local; después integrar Whetzy read-only y ampliar los dominios institucionales.

## 7. Entregables y límites de esta auditoría

- `docs/WI_HORAS_SCORECARD_ADVERSARIAL_SNAPSHOT_2026-11-30.json`: snapshot machine-readable con hashes, conteos, estados y limitaciones.
- `Horas/trabajo.md`: reconciliación añadida como sección 32 y notas 32A/32B de CI, preservando los cortes históricos.
- Esta rama no cambia `main`, no fusiona PRs, no toca `Neopram/whetzy` y no configura cuentas ni secretos.
- No se ejecutaron tests localmente, no se levantó Mission Control, no se inició RuntimeHost y no se probó ningún servicio en Windows. El Actions run 46326451187 falló sin pasos/logs accesibles; no es evidencia de test PASS ni FAIL.
