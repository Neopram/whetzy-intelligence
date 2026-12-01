# WI AXIOM — Ley operativa de auditoría, evolución y verificación

**Identificador:** AXIOM-WI  
**Versión:** 1.0  
**Fecha de establecimiento:** 2026-12-01  
**Estado:** Obligatorio para las sesiones de auditoría y evolución que sigan este protocolo  
**Rama inicial:** `audit/axiom-wi-2026-12-01`  
**Baseline inicial:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`

> AXIOM significa **Auditable eXploration, Integrity, Ownership & Measured Evolution**.  
> Su regla central: ninguna capacidad se considera completa por estar descrita, escrita o prometida. Debe estar trazada, conectada, verificada y respaldada por evidencia reproducible.

---

## 1. Propósito y alcance

AXIOM es el método de gobierno técnico para determinar qué existe realmente en WI, qué está conectado, qué funciona, qué falta, dónde falta y qué cambios son necesarios para alcanzar los objetivos aprobados.

Cubre, como mínimo:

- arquitectura, módulos, paquetes, interfaces, contratos y dependencias;
- documentación, decisiones, planes, propuestas, ramas y pull requests;
- API, rutas, UI, agentes, tareas, planificación y ciclos de misión;
- datos, persistencia, eventos, migraciones, exportación, restauración y retención;
- configuración, variables de entorno, defaults, feature flags y sincronización;
- identidad, autorización, secretos, seguridad, privacidad y límites entre WI y Whetzy;
- proveedores, conectores, modelos, integraciones y operación externa;
- motores de investigación, capital, ventures, ingresos y sus límites legales;
- pruebas, CI, E2E, builds, despliegues, monitorización, recuperación y rollback.

AXIOM no convierte automáticamente una propuesta institucional en una capacidad implementada. El estado de cada elemento se mide por separado.

## 2. La ley AXIOM

Las siguientes reglas son obligatorias. Una conclusión o cambio que las incumpla no puede declararse validado.

### Ley 1 — Identidad inmutable de la evidencia

Toda sesión debe fijar el repositorio, rama, SHA exacto, fecha, alcance y referencias inspeccionadas. Una prueba ejecutada sobre otro SHA no demuestra el estado del SHA auditado.

### Ley 2 — Ninguna afirmación sin ancla

Cada hallazgo debe señalar evidencia localizable: ruta de archivo, símbolo, endpoint, esquema, migración, test, ejecución, log o artefacto. Las inferencias se etiquetan como hipótesis, nunca como hechos.

### Ley 3 — La documentación no prueba implementación

Una capacidad documentada se registra como DOCUMENTED. Solo pasa a FOUND/IMPLEMENTED cuando se encuentra código u otro artefacto ejecutable que la realice. Un test escrito no equivale a un test ejecutado; un test ejecutado no equivale a uno aprobado.

### Ley 4 — Trazabilidad de extremo a extremo

Para cada capacidad relevante se traza, cuando aplique, esta cadena:

`objetivo → requisito → módulo/símbolo → interfaz/API/UI → autorización → configuración → datos/eventos → consumidor/productor → pruebas → ejecución exact-SHA → runtime/operación`

Toda ruptura se registra con su ubicación y causa probable. No se inventan archivos nuevos cuando el hueco real es una función ausente, una conexión rota o un contrato incompatible dentro de archivos existentes.

### Ley 5 — Inventario sin vanity metrics

Se cuentan por separado archivos rastreados, directorios, módulos, símbolos, rutas, contratos, migraciones, tests y capacidades. El número de archivos no es una medida de completitud. El total esperado de archivos solo se calcula cuando existe un manifiesto de entregables aprobado y sin duplicados.

### Ley 6 — Diferenciar ausencia, desconexión y fallo

Cada brecha debe clasificarse, como mínimo, en una o más categorías:

- `MISSING_ARTIFACT`: falta un artefacto requerido.
- `MISSING_SYMBOL`: falta una clase, función, método o contrato requerido.
- `PARTIAL_IMPLEMENTATION`: existe una parte, pero no cubre el requisito.
- `UNWIRED`: productor y consumidor existen, pero no están conectados.
- `CONTRACT_DRIFT`: firmas, payloads, eventos, schemas o versiones no coinciden.
- `CONFIG_DRIFT`: código, configuración, entorno y documentación divergen.
- `AUTHORIZATION_GAP`: identidad, permiso o política ausente/incorrecta.
- `PERSISTENCE_GAP`: no hay persistencia, consistencia o recuperación demostrada.
- `TEST_MISSING`, `TEST_NOT_EXECUTED`, `TEST_FAILED`: estados distintos y no intercambiables.
- `INTEGRATION_CONFLICT`: cambios incompatibles, duplicados o solapados entre ramas.
- `OPERATIONAL_GAP`: no se ha probado runtime, monitorización, recuperación o rollback.
- `BLOCKED_EXTERNAL`: depende de acceso, credenciales, servicio o aprobación no disponible.

### Ley 7 — Estado basado en evidencia

Cada capacidad usa uno de estos estados, sin saltarse etapas:

| Estado | Significado |
|---|---|
| `PROPOSED` | Idea o requisito propuesto, todavía no aprobado como alcance. |
| `DOCUMENTED` | Descrita en una fuente identificada. |
| `FOUND` | Se localizó el artefacto correspondiente en el SHA auditado. |
| `IMPLEMENTED` | Existe implementación que cubre el requisito inspeccionado. |
| `INTEGRATED` | Se trazó la conexión real entre sus componentes y contratos. |
| `TEST_AUTHORED` | Existe prueba automatizada pertinente. |
| `TEST_EXECUTED` | La prueba se ejecutó y se guardó evidencia en el SHA identificado. |
| `TEST_PASSED` | La ejecución terminó aprobada; se conserva run/log/resultado. |
| `OPERATIONAL` | Se observó funcionamiento en un entorno real autorizado. |
| `RESILIENT` | Recuperación, degradación, restauración y rollback fueron probados. |
| `BLOCKED` | La evidencia o autorización necesaria no está disponible. |

Un mismo subsistema puede tener distintos estados por capacidad. No se publica un porcentaje global sin pesos definidos y evidencias comparables.

### Ley 8 — Cambios mínimos y no destructivos

Primero se reutiliza y corrige lo existente. No se reescribe un módulo ni se mueve un archivo por preferencia estética. Antes de reorganizar se debe conocer quién importa, llama, configura, documenta, prueba o despliega ese componente.

Cada cambio debe identificar:
1. problema demostrado;
2. contrato que debe preservar;
3. superficies y consumidores afectados;
4. cambio mínimo propuesto;
5. pruebas de regresión;
6. plan de reversión.

### Ley 9 — Separación de autoridad y entornos

El agente puede dirigir el análisis, mantener el plan, proponer dependencias y ejecutar cambios autorizados en una rama aislada. La autoridad final sobre decisiones irreversibles sigue perteneciendo al Founder.

Por defecto:
- `READ_ONLY_FORENSIC`: lectura y análisis, sin modificar repositorio.
- `ISOLATED_WRITE`: cambios documentales o de código solo en una rama de trabajo identificada.
- `VALIDATION`: pruebas en un entorno aislado, sin activar sistemas externos.
- `PRODUCTION`: requiere autorización explícita y separada.

AXIOM no autoriza por sí solo fusionar a `main`, desplegar, activar agentes/proveedores, utilizar credenciales reales, leer datos externos de Whetzy, mover dinero, operar wallets, ejecutar trading, publicar productos ni borrar datos.

### Ley 10 — Las ramas son evidencia, no autoridad automática

Cada PR y rama se inventaría por SHA, base, estado, contenido exclusivo, solapamientos, conflictos, tests y valor vigente. No se importan ramas completas a ciegas. El trabajo histórico se conserva como procedencia y solo se rescata lo que siga siendo único, válido y compatible.

### Ley 11 — Verificación independiente y límites de la IA

Una misma IA representando varios papeles no constituye revisión verdaderamente independiente. Las comprobaciones deterministas, los tests, los logs exact-SHA, las revisiones externas y la aprobación del Founder mantienen su valor propio.

El bucle permitido es:

`descubrir → trazar → formular hipótesis → comprobar → especificar → cambio mínimo → test → revisión adversarial → verificación → registrar → siguiente brecha`

El bucle debe tener límite de alcance y criterio de salida. Repetirlo sin evidencia de aceptación no equivale a progreso.

### Ley 12 — Cierre de sesión obligatorio

Ninguna sesión termina sin:
- identificador y objetivo;
- baseline SHA y alcance;
- trabajo realizado;
- archivos leídos y modificados;
- hallazgos con evidencia y severidad;
- pruebas ejecutadas o explicación de por qué no se ejecutaron;
- decisiones y autorizaciones;
- pendientes, riesgos y siguiente sesión;
- estimación y esfuerzo efectivo, distinguiendo lo medido de lo estimado.

Si el trabajo queda incompleto, se marca `OPEN` o `PARTIAL`; nunca se redacta un cierre ficticio.

---

## 3. Protocolo de trabajo de cada sesión

Cada sesión se registra en `docs/axiom/sessions/` con nombre `AXIOM-NNN-YYYY-MM-DD.md`.

Plantilla obligatoria:

1. **Session ID / status / date**
2. **Objective and acceptance criteria**
3. **Repository, branch, base SHA and target SHA**
4. **Read set** — archivos, PRs, commits, workflows, artefactos inspeccionados
5. **Method** — consultas, análisis estático, trazado, pruebas y límites
6. **Findings** — severidad P0–P3, clasificación, ubicación y evidencia
7. **Traceability** — requisito → código → configuración → datos → interfaz → tests
8. **Changes** — cada archivo creado/modificado/eliminado, motivo y diff
9. **Verification** — comando/run, SHA, resultado y logs
10. **Decisions / approvals** — qué se decidió y quién lo autorizó
11. **Residual risks and blockers**
12. **Effort** — estimado y real, sin inventar tiempo no medido
13. **Next session** — objetivo, dependencias y criterio de cierre

## 4. Programa inicial y cálculo de sesiones

La estimación se recalibró después del inventario de 785 archivos, del hallazgo de 191 documentos Markdown fuera del índice y de la discrepancia entre los registros de aceptación. El audit ahora contiene **13 sesiones planificadas** y un presupuesto inicial de **48–62 horas efectivas**.

| Sesión | Alcance principal | Horas |
|---:|---|---:|
| 001 | Ley AXIOM, baseline, inventario inicial y control de trabajo | 2–3 |
| 002 | Corpus documental, autoridad, contradicciones y supersession | 4–5 |
| 003 | Integridad de acceptance registries, IDs, CAPs, waves y taxonomías | 4–6 |
| 004 | Inventario íntegro de archivos, hashes, símbolos y artefactos | 4–5 |
| 005 | Arquitectura Python, paquetes, imports y dependencias | 4–5 |
| 006 | Rutas/API/UI, eventos de interacción y trazado frontend-backend | 4–5 |
| 007 | Persistencia, modelos, eventos, migraciones, exportación y recovery | 4–5 |
| 008 | Configuración, variables, defaults, schemas y sincronización | 3–4 |
| 009 | Agentes, coordinación, misiones, scheduling y ciclo JARVIS | 3–4 |
| 010 | Seguridad, identidad, permisos, privacidad y frontera Whetzy | 4–5 |
| 011 | Proveedores, integraciones, finanzas, ventures, licencias y dependencias externas | 4–5 |
| 012 | Tests, CI, E2E, packaging, builds, despliegue y observabilidad | 4–5 |
| 013 | Gap ledger completo, código esperado, orden de dependencias y plan de reorganización | 4–5 |

**Después de la auditoría:** previsión separada de 15–30 sesiones (60–120 horas) para implementación y reorganización justificada, más 4–6 sesiones (16–24 horas) para verificación y endurecimiento.

**Total recalibrado:** **32–49 sesiones y 124–206 horas efectivas**. Las cifras son un presupuesto de ingeniería, no una promesa de fecha de entrega. Se recalculan después de cada sesión según el volumen y la complejidad real.

La sesión se cierra por criterios de aceptación y evidencia, no porque se haya agotado el tiempo presupuestado. Una sesión puede prolongarse, dividirse o abrir una nueva sesión documentada si descubre un alcance adicional.

## 5. Criterio para calcular qué código falta

AXIOM no calcula código faltante restando el número de archivos existentes a un número teórico. Construye un *Gap Ledger* con una fila por capacidad o contrato:

| Campo | Contenido |
|---|---|
| Capability ID | Identificador estable |
| Requirement | Requisito y fuente autoritativa |
| Current evidence | Archivo, símbolo, SHA y comportamiento encontrado |
| Expected behavior | Contrato observable y criterios de aceptación |
| Missing / broken location | Ruta y símbolo exactos, o declaración de que el hueco no es un archivo |
| Defect class | Categoría de la Ley 6 |
| Dependencies | Consumidores, productores, schemas, configs y permisos |
| Required change | Código o configuración esperados, especificados antes de editar |
| Tests | Pruebas necesarias, estado y evidencia |
| Priority | P0–P3 y justificación |
| Closure evidence | Condiciones exactas para cerrar la brecha |

El detalle de código esperado se escribe solo después de comprobar el flujo existente y los contratos relacionados. Se evitarán duplicar servicios, rutas, fuentes de verdad, modelos de datos o configuraciones.

## 6. Priorización

- **P0 — Bloqueante / riesgo crítico:** pérdida o corrupción de datos, acceso no autorizado, aislamiento roto, operación financiera o externa no aprobada, o fallo de integridad.
- **P1 — Capacidad central rota:** impide un ciclo institucional esencial o la frontera segura con Whetzy.
- **P2 — Integración o calidad:** capacidad parcial, desacoplada, no observable o con pruebas insuficientes.
- **P3 — Mejora:** rendimiento, ergonomía, documentación secundaria o limpieza sin impacto bloqueante.

La prioridad se justifica por impacto y evidencia, no por el tamaño aparente del cambio.

## 7. Política de reorganización del repositorio

No se reorganiza por intuición. Una reorganización debe aportar:
- mapa de dependencias antes/después;
- evidencia de duplicación, acoplamiento, autoridad ambigua o ubicación incorrecta;
- límites de paquete y contratos preservados;
- plan incremental, migración y rollback;
- tests de compatibilidad y búsqueda de referencias residuales.

Se prefiere reorganización incremental con adaptadores y deprecación explícita. Los archivos históricos, evidencias y procedencia no se eliminan por limpieza.

## 8. Estado y entregables del programa

Los entregables obligatorios serán:

1. **Baseline Manifest** — inventario exacto fijado por SHA.
2. **Document Authority Ledger** — autoridad, vigencia, contradicciones y supersession.
3. **Architecture & Dependency Atlas** — módulos, símbolos, interfaces y dependencias.
4. **API/UI Contract Map** — rutas, consumidores y controles.
5. **Data & Migration Map** — persistencia, eventos y recuperación.
6. **Configuration Synchronization Matrix** — fuentes, defaults, consumers y divergencias.
7. **Security & Boundary Register** — identidades, permisos, datos y fronteras.
8. **Test & Runtime Evidence Matrix** — tests escritos/ejecutados/aprobados y evidencia runtime.
9. **Gap Ledger** — todo lo ausente, parcial, desconectado, incompatible o no demostrado.
10. **Reorganization & Closure Plan** — secuencia de cambios mínimos, riesgos y verificación.

El programa no se declara completo hasta que cada capacidad del alcance tenga estado y evidencia, cada P0/P1 tenga resolución o aceptación explícita de riesgo, y los gates operacionales definidos estén probados.

---

## 9. Relación con el trabajo previo

AXIOM no reemplaza la arquitectura de WI, su roadmap, ni el trabajo PHOENIX/NÉMESIS/JARVIS. Es la ley de procedimiento y evidencia para auditar, reconciliar y evolucionar ese trabajo. Los documentos que existan solo en ramas o PRs Draft se registran como evidencia candidata, no como contenido ya incorporado a `main`.

**Regla de cierre del Founder:** preservar lo que funciona, demostrar lo que se afirma, reparar lo que está roto y construir únicamente lo que falte de verdad.
