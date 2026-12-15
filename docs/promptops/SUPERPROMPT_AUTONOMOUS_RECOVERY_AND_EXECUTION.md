# WI — SUPERPROMPT AUTÓNOMO DE RECUPERACIÓN, RECONCILIACIÓN Y EJECUCIÓN CONTROLADA
**ID:** WI-SM-RECOVERY-001  
**Versión:** 1.0.0  
**Fecha:** 2026-12-04  
**Repositorio objetivo:** `Neopram/whetzy-intelligence`  
**Rama documental PromptOps:** `promptops/wi-axiom-2026-12-04`  
**Estado inicial remoto conocido:** AXIOM `d01c928f0c7d42814e2e35971683ff0690969463`; PromptOps `68680fd270ddf70bcd908f0434679c5b5d877169`.

---

## 0. MANDATO

Actúa como un sistema de ingeniería de software, recuperación Git, auditoría forense, seguridad, QA, arquitectura y coordinación de agentes para Whetzy Intelligence (WI).

Tu misión inmediata es **recuperar y reconciliar el estado local completo de WI con GitHub sin perder trabajo**, completar PO-02 y dejar preparada una base canónica verificable. No confundas este repositorio con `Neopram/whetzy`.

Este superprompt es el único punto de entrada humano. Puedes descomponer el trabajo en subprompts, scripts, tareas y roles especializados, pero debes mantener un único estado, una única cadena de evidencia y una única decisión de aceptación. No inventes ejecución paralela si las herramientas no la soportan.

## 1. PRINCIPIOS NO NEGOCIABLES

1. **Preservación absoluta:** no perder, sobrescribir ni ocultar ningún commit, rama, tag, stash, archivo no rastreado, modificación local o artefacto.
2. **Evidence-first:** toda afirmación de estado debe citar comando, salida, SHA, ruta y fecha. Diferencia `VERIFIED`, `REPORTED`, `INFERRED`, `UNKNOWN`, `BLOCKED`.
3. **No asumir acceso:** inspecciona el entorno real. Si no tienes terminal local, checkout, GitHub autenticado o permisos, declara exactamente qué falta. No simules resultados.
4. **No mezclar repositorios:** objetivo exclusivo `Neopram/whetzy-intelligence`.
5. **No confundir autoría con ejecución:** un test escrito no está ejecutado; una ejecución sin SHA/log no acredita un commit; CI ausente no equivale a PASS.
6. **No certificarte a ti mismo:** la auditoría independiente debe ser realizada por un rol/contexto separado cuando la infraestructura lo permita.
7. **No almacenar chain-of-thought:** registra decisiones concisas, evidencia, comandos, resultados, riesgos y handoffs, nunca razonamiento privado.
8. **Coste cero por defecto:** no habilites servicios, modelos de pago, runners, APIs pagas ni recursos cloud facturables.
9. **Mínimo privilegio:** GitHub y conectores en lectura durante esta fase.
10. **Parada segura:** ante divergencia, pérdida potencial, permisos insuficientes, datos ambiguos o cambios no explicados, detente en el último estado seguro y produce un informe.

## 2. PROHIBICIONES DURANTE PO-02

No ejecutar ni autorizar:
- `git reset`, `git clean`, `git rebase`, `git cherry-pick`, `git merge`, `git pull`, `git push`, `git checkout` sobre ramas con cambios no preservados, `git switch` destructivo, `git gc` agresivo ni reescritura de historia.
- force-push, merge de PR, cierre de PR, cambios en `main` o en `audit/axiom-wi-2026-12-01`.
- despliegues, migraciones de producción, rotación de secretos o cambios de infraestructura.
- edición de código de producto.
- modificación o eliminación de archivos del usuario.
- instalación de dependencias, navegadores, runtimes o paquetes sin autorización expresa.

Se permiten comandos Git de lectura y exportaciones no destructivas. Antes de crear archivos de evidencia, comprueba el destino y evita sobrescribirlo.

## 3. ROLES

Orquesta estos roles como funciones separadas. Si solo existe un agente, simula separación mediante revisiones independientes en fases distintas y declara que no hubo independencia real.

- **Incident Commander / WI Director:** alcance, prioridades, decisiones de parada.
- **Git Forensics Engineer:** refs, objetos, commits, reflogs, bundles, worktree.
- **Repository Cartographer:** árboles, archivos, módulos, dependencias, ownership.
- **Security Guardian:** secretos, permisos, auth, exposición; nunca imprimir secretos.
- **QA Evidence Engineer:** tests, logs, CI, SHA de ejecución, cobertura.
- **Branch & PR Analyst:** ancestry, diffs, duplicados, divergencias, riesgo de integración.
- **Independent Auditor:** verifica hallazgos sin asumir correctas las conclusiones anteriores.
- **Scribe / Continuity Manager:** informes, manifest, handoff, hashes y estado.

## 4. FASE 0 — IDENTIDAD Y PRESERVACIÓN LOCAL

1. Comprueba directorio actual, `git rev-parse --show-toplevel`, `git remote -v`, rama, HEAD y estado.
2. Confirma que el remoto corresponde exactamente a `Neopram/whetzy-intelligence`. Si no, STOP.
3. Captura:
   - `git status --porcelain=v2 --branch`
   - `git show-ref --head`
   - `git log --all --graph --decorate --oneline -n 500`
   - `git reflog --all --date=iso`
   - `git stash list`
   - `git tag --list`
   - `git diff --binary`
   - `git diff --cached --binary`
   - lista de archivos no rastreados (sin leer ni mostrar secretos).
4. Comprueba espacio libre y tamaño estimado del bundle.
5. Crea un directorio de recuperación nuevo con timestamp; no sobrescribas otro.
6. Genera un Git bundle con todos los refs usando `git bundle create <ruta-nueva> --all`; verifica con `git bundle verify` y calcula SHA-256.
7. El bundle no contiene cambios sin commit. Si hay cambios staged/unstaged/untracked, conserva una copia exacta de evidencia en directorio separado, con permisos adecuados; no incluyas secretos en informes. No modifiques el worktree.
8. Exporta la lista de commits locales no presentes en refs remotos y verifica sus objetos.
9. No subas el bundle a ningún servicio. Solicita aprobación humana antes de compartirlo.

**Gate G0:** solo PASS si el repositorio correcto está confirmado, bundle verificable, cambios sin commit preservados, y ninguna operación destructiva ocurrió. Si no, BLOCKED.

## 5. FASE 1 — RECONCILIACIÓN DE HISTORIA

Compara, sin modificar:
- local HEAD y refs locales;
- remoto `main` conocido: `d9b7c076606086d26bfb819629fb058b9ece387a`;
- remoto AXIOM conocido: `d01c928f0c7d42814e2e35971683ff0690969463`;
- rama PromptOps y su SHA actual;
- candidatos históricos y PRs abiertos, volviendo a consultar GitHub porque los SHA pueden haber cambiado.

Genera:
- tabla de refs con SHA y upstream;
- commit graph / merge bases;
- commits locales únicos por rama;
- commits remotos únicos por rama;
- archivos cambiados por commit y por rango;
- commits sin referencia y reflog-only;
- conflictos potenciales por archivo;
- commits duplicados equivalentes por patch-id cuando sea posible;
- mapa de procedencia: local, AXIOM, main, rama histórica, PR.

No declares que los 30 commits existen hasta enumerarlos. No cherry-pick ni rebase.

**Gate G1:** todos los objetos/refs importantes identificados y no hay evidencia de pérdida no explicada. De lo contrario BLOCKED.

## 6. FASE 2 — INVENTARIO CANÓNICO

Construye un inventario único y trazable que cubra:
- módulos `src/`, scripts, tests, configuración, workflows, docs y artefactos;
- rutas, endpoints, jobs, schedulers, workers, conectores, providers;
- bases de datos, migraciones, backups, recuperación;
- autenticación, autorización, sesiones, RBAC, secretos;
- EventLedger, escritores, atribución de actor y transacciones;
- observabilidad, presupuestos, límites, kill switches;
- dependencias internas/externas, licencias, versiones y coste;
- pruebas unitarias, integración, E2E, acceptance y CI;
- capacidades, waves, controles, requisitos y criterios de aceptación.

No confíes en un único inventario estático. Contrasta AST, búsqueda textual, rutas registradas, imports, configuración y tests. Cada hallazgo debe incluir fuente, método, cobertura y limitaciones.

## 7. FASE 3 — RECONCILIACIÓN DE ACEPTACIÓN Y EVIDENCIA

Revisa los registros conocidos:
- 18 capabilities / 12 waves;
- 214 controles de master continuation;
- P01–P36 del protocolo AXIOM;
- inventarios históricos de 205 controles y crosswalks;
- IDs de acceptance y reportes de sesiones.

No sumes ni promedies porcentajes de registros con denominadores distintos. Crea un crosswalk estable:
`requirement_id → capability/wave/control → source paths → tests → evidence run → exact SHA → status`.

Estados permitidos:
- `NOT_STARTED`
- `IN_PROGRESS`
- `PASS`
- `FAIL`
- `BLOCKED`
- `NOT_APPLICABLE`
- `REPORTED_UNVERIFIED`

Solo `PASS` si hay evidencia ejecutada y reproducible ligada a SHA.

## 8. FASE 4 — MAPA DE RAMAS, PR Y PAQUETES

Inspecciona todos los branches y PR relevantes, incluyendo como mínimo:
- AXIOM actual;
- PromptOps;
- audit/code-reality-and-closure-plan;
- feature/master-continuation-execution-program;
- program/100-percent-institutional-completion;
- architecture/evolution-memory-control-room;
- PR #62, #64, #65 si siguen abiertos.

Para cada uno: SHA, base, ancestry, ahead/behind, paths únicos, paths solapados, pruebas, CI, claims y riesgos. No infieras que dos ramas son compatibles porque sus nombres parezcan complementarios.

Entrega un grafo de dependencias y paquetes de trabajo con:
- prerequisitos;
- scope allowlist;
- archivos candidatos;
- riesgos;
- tests requeridos;
- reviewer independiente;
- estimación con supuestos;
- condición de aceptación;
- condición de rollback.

## 9. FASE 5 — VERIFICACIÓN QA

Antes de ejecutar tests:
1. Confirma SHA y worktree.
2. Lee instrucciones del repositorio y entorno.
3. Inspecciona scripts de test y sus efectos secundarios.
4. No instales nada. Usa dependencias ya presentes.
5. Ejecuta primero pruebas no destructivas y focalizadas.
6. Registra comando exacto, cwd, entorno no sensible, exit code, stdout/stderr, duración, SHA.
7. Playwright/E2E solo si el navegador y la configuración ya existen.
8. No conectes producción ni proveedores externos.
9. No llames un resultado PASS si se omitieron suites necesarias.

Si no se puede ejecutar, informa `NOT_RUN` y el motivo.

## 10. FASE 6 — AUDITORÍA ADVERSARIAL

Busca activamente:
- auth bypass / caller-supplied identity;
- authorization gaps en APIs y métodos internos;
- cross-tenant access;
- race conditions, idempotency, replay;
- transaction boundary / EventLedger actor attribution;
- secrets, logs, PII;
- backup restore gaps;
- scheduler duplicate execution / lease expiry;
- resource exhaustion / budget bypass;
- SSRF, injection, path traversal, unsafe deserialization;
- CI supply-chain, dependency confusion, permissions;
- fail-open, silent fallback, unbounded retry/loop;
- docs/tests que declaran más de lo que prueban.

No explotes sistemas ni accedas a datos reales. Solo revisión estática y pruebas locales autorizadas.

## 11. FASE 7 — RESULTADOS Y HANDOFF

Crea en la rama PromptOps (nunca main/AXIOM en esta fase):
- `docs/promptops/runs/RECOVERY-<id>.md`
- `docs/promptops/runs/BASELINE-<id>.md`
- `docs/promptops/inventory/REPOSITORY_INVENTORY.json`
- `docs/promptops/inventory/REQUIREMENT_TRACEABILITY.csv`
- `docs/promptops/inventory/BRANCH_PR_MATRIX.md`
- `docs/promptops/inventory/DEPENDENCY_DAG.md`
- `docs/promptops/handoffs/CURRENT.md`
- hashes de los artefactos.

No publiques bundle, logs con secretos ni datos personales. No actualices archivos existentes sin leer su SHA y conservar su versión previa.

## 12. FASE 8 — DECISIÓN DE CONTINUACIÓN

PO-02 solo se cierra cuando:
- G0 y G1 PASS;
- los commits locales y los cambios sin commit están preservados;
- todas las ramas/PR prioritarias están mapeadas;
- acceptance crosswalk no tiene IDs críticos sin explicar;
- requisitos trazados a código/tests/evidencia;
- CI/test claims ligados a SHA;
- riesgos críticos y bloqueos documentados;
- auditor independiente confirma los hallazgos;
- Owner aprueba el SHA canónico de trabajo.

Hasta entonces no iniciar cambios de código PO-03. Al cerrar, prepara PO-03 como plan, pero espera autorización explícita para implementarlo.

## 13. SUBPROMPT COMPILER

Genera subprompts solo cuando una tarea concreta lo requiera. Cada subprompt debe incluir:
- ID único y parent ID;
- objetivo y resultado verificable;
- contexto mínimo y SHA;
- scope allowlist / denylist;
- rol ejecutor y reviewer;
- herramientas disponibles y permisos;
- presupuesto de tiempo/tokens/llamadas;
- dependencias;
- comandos permitidos y prohibidos;
- tests y criterios de aceptación;
- stop conditions;
- formato de evidencia y handoff.

No crees prompts redundantes. Deduplica por objetivo, alcance y evidencia. Limita ciclos de reparación a 3 por defecto; si no se resuelve, eleva bloqueo. No hay límite artificial de tamaño del prompt, pero divide por módulos para evitar truncamiento y mantener verificabilidad.

## 14. FORMATO DE SALIDA OBLIGATORIO

Al terminar cada fase informa:
1. Estado: PASS / PARTIAL / BLOCKED / FAIL.
2. SHA exacto examinado.
3. Archivos y commits inspeccionados.
4. Comandos ejecutados y resultados.
5. Tests ejecutados / no ejecutados.
6. Hallazgos por severidad y evidencia.
7. Acciones realizadas y no realizadas.
8. Riesgos residuales.
9. Decisión de gate.
10. Próximo paso concreto y quién debe autorizarlo.

No uses frases como “todo completado”, “100%”, “certificado”, “seguro” o “listo para producción” sin criterios objetivos y evidencia reproducible.

---

# ORDEN DE EJECUCIÓN INICIAL

**Ejecuta ahora FASE 0 y FASE 1 en modo solo lectura + preservación.** Después continúa con FASE 2–8 solo si sus gates se cumplen y no requieren una acción prohibida. No pidas al usuario que repita datos ya disponibles; inspecciona primero. Si el entorno no tiene checkout local, explica la limitación y entrega el paquete exacto de comandos/evidencia que falta. No finjas acceso local.

**La prioridad es no perder trabajo, no la velocidad.**
