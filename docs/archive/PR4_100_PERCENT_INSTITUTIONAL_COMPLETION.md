> Historical source preserved from the original Headquarters branch (PR #3/#4). This document is retained for architectural provenance. The active runtime, Whetzy boundary and completion baseline are governed by the current PR #24 integration and WI 2.0 master transformation document. Do not treat this historical document as proof of production readiness.

# WI — Programa de cierre institucional al 100%

**Branch:** `program/100-percent-institutional-completion`  
**Estado:** programa de trabajo; no implica que las capacidades estén implementadas.  
**Principios:** presupuesto inicial cero, autonomía controlada, mínimo privilegio, evidencia verificable, separación entre demo y runtime, revisión humana para acciones reservadas.

## Qué significa 100%

Una dimensión solo puede declararse al 100% cuando:
1. Sus requisitos funcionales están implementados y documentados.
2. Tiene pruebas automatizadas y pruebas de integración relevantes.
3. Sus límites, fallos y dependencias externas están explícitos.
4. Tiene observabilidad, auditoría y recuperación cuando corresponda.
5. Se integra con las dimensiones de las que depende.
6. No confunde datos ficticios, simulaciones o propuestas con actividad real.
7. No requiere una acción privilegiada que no haya sido autorizada.

El 100% significa cumplimiento de un alcance definido y mantenible, no perfección matemática ni ausencia de futuras mejoras.

## Las 18 dimensiones y sus criterios de salida

| # | Dimensión | Criterio verificable para 100% |
|---|---|---|
| 1 | Identidad, perfiles y sociedad de agentes | Identidades versionadas; responsabilidades, límites, capacidades declaradas, conflictos y relaciones; ciclo de vida y sucesión documentados. |
| 2 | Runtime multiagente | Ejecución real aislada; registro de cada invocación; cancelación, timeout, retries, idempotencia, límites de concurrencia y recuperación; ningún agente se presenta activo sin heartbeat verificable. |
| 3 | Orquestación y misiones | Planificación, dependencias, asignación, colaboración, handoffs, checkpoints, bloqueo, escalado, cancelación y cierre basado en objetivos y evidencia. |
| 4 | Gobierno y autoridad | RBAC/ABAC de denegación por defecto; scopes por herramienta, dato, tarea, acción, duración y cuota; aprobaciones humanas; separación de funciones; sucesión sin herencia automática de privilegios. |
| 5 | Seguridad y aislamiento | Threat model, sandbox, secretos fuera del cliente, SSRF/prompt-injection defenses, validación de entradas, límites de recursos, revisión de dependencias y pruebas de abuso. |
| 6 | Memoria institucional | Memoria episódica, semántica y procedimental con procedencia, versión, retención, corrección, contradicciones, recuperación evaluada y controles de acceso. |
| 7 | Academia y formación continua | Currículos adaptativos, objetivos medibles, evaluación independiente, práctica, mentoría, prerequisitos y certificación interna basada en evidencia, no XP. |
| 8 | Especializaciones transversales | Rutas para adquirir especialidades entre departamentos, revisión por pares, límites de competencia y evaluación de transferencia a tareas nuevas. |
| 9 | Competencia y reputación | Rankings contextualizados por calidad, reproducibilidad, calibración, colaboración, corrección y mentoring; sin convertir reputación en permiso. |
| 10 | Investigación e inteligencia global | Fuentes autorizadas, ingesta segura, citas/procedencia, deduplicación, frescura, evaluación de calidad, incertidumbre y briefs reproducibles. |
| 11 | Innovación y descubrimiento de oportunidades | Pipeline de hipótesis, validación de problema/mercado, experimentos de bajo coste, scoring con incertidumbre y aprobación humana antes de compromisos. |
| 12 | Estrategia y dirección | Objetivos, métricas, escenarios, dependencias, revisión periódica, registro de decisiones y trazabilidad entre estrategia y misiones. |
| 13 | Marketing y distribución | Investigación de audiencia, posicionamiento, calendario, producción multiformato, experimentos de canal, atribución y aprobación humana de publicaciones. |
| 14 | Creatividad y producción de contenido | Briefs, guiones, activos, revisión editorial, derechos/licencias, consistencia de marca y control de calidad antes de publicar. |
| 15 | Inteligencia financiera y cuantitativa | Datos y fuentes trazables, backtesting reproducible, costes/riesgo, paper research y límites; sin trading, custodia, transferencias ni ejecución autónoma. |
| 16 | Integración con Whetzy | Deshabilitada por defecto; identidad separada; lectura mínima autorizada; contratos versionados, auditoría, pruebas de aislamiento; ningún cambio en el repo Whetzy desde WI. |
| 17 | Oficina virtual y experiencia RPG | Campus navegable y accesible, estado conectado al runtime real, interacción útil de principio a fin; modo demo claramente separado; progreso lúdico nunca concede autoridad. |
| 18 | Operación, calidad y sostenibilidad | CI ejecutada, pruebas E2E, observabilidad, backups/restores, gestión de incidentes, límites de coste, documentación, runbooks y métricas de fiabilidad. |

## Orden de ejecución y puertas de calidad

### Fase 0 — Baseline reproducible
- Inventariar código, ramas, PRs, dependencias, pruebas, despliegues y límites actuales.
- Corregir discrepancias entre documentación y comportamiento.
- Definir contratos, threat model, arquitectura objetivo y matriz de aceptación.
- Mantener la demo pública aislada y con datos ficticios.
- **Gate:** baseline reproducible; ningún estado ficticio etiquetado como real.

### Fase 1 — Núcleo seguro
- Identidad y registro de agentes.
- Policy engine default-deny, autorización por acción y aprobaciones.
- Ledger de eventos, correlación, provenance y auditoría.
- Scheduler/orquestador con límites, cancelación y recuperación.
- Sandbox y gestión de secretos.
- **Gate:** pruebas negativas de permisos, aislamiento y replay; ningún privilegio derivado de nivel, reputación o cargo nominal.

### Fase 2 — Runtime y colaboración real
- Adaptador de modelo intercambiable, deshabilitado hasta configurar credenciales.
- Runtime controlado y observabilidad de sesiones.
- Misiones con objetivos, artefactos, handoffs, revisiones y cierre por evidencia.
- Evaluación independiente de resultados y revisión adversarial.
- **Gate:** equipo pequeño de agentes supera tareas multi-etapa reproducibles sin simular actividad.

### Fase 3 — Conocimiento, memoria y academia
- Memoria con procedencia, control de acceso, contradicciones y recuperación evaluada.
- Investigación web/PDF con allowlist, límites y defensa ante contenido hostil.
- Academia, mentoría y especializaciones con evaluaciones objetivas.
- **Gate:** demostrar aprendizaje/transferencia en pruebas ciegas; XP y reputación no sustituyen evaluación.

### Fase 4 — Departamentos especializados
- Estrategia, producto, ingeniería, seguridad, operaciones, research, marketing, contenido, distribución, finanzas y auditoría.
- Cada departamento recibe herramientas y scopes mínimos; resultados con evidencias y revisión cruzada.
- **Gate:** misiones interdepartamentales con trazabilidad de extremo a extremo y costes medidos.

### Fase 5 — Oficina virtual RPG conectada
- Campus 2D/3D navegable, personajes, espacios, conversaciones y reuniones.
- Mostrar presencia, misiones y estados únicamente desde eventos/runtime reales.
- Quests con objetivos verificables; habilidades con pruebas; inventario y reputación lúdicos sin autoridad.
- Persistencia multiusuario solo cuando exista backend seguro; modo local claramente etiquetado.
- **Gate:** flujos completos probados en navegador, teclado y móvil; sin controles decorativos.

### Fase 6 — Integraciones y operación sostenida
- Conectores en modo lectura primero, permisos granulares, revocación y auditoría.
- Integración Whetzy solo con contrato y aprobación específica, inicialmente apagada.
- CI, E2E, backup/restore, incident response, presupuestos y observabilidad.
- **Gate:** revisión de seguridad y operación; acciones externas reservadas requieren aprobación humana explícita.

## Matriz de autoridad no negociable

- XP, nivel, clase, renombre, monedas, ranking, antigüedad, mentoría o sucesión no conceden permisos.
- Los perfiles describen funciones; el motor de políticas decide cada acción.
- Los agentes pueden investigar, comparar, redactar, simular, probar y recomendar dentro de sus scopes.
- Publicar, contactar terceros, comprar, firmar, mover dinero, operar activos, cambiar permisos o modificar sistemas externos requiere autorización humana específica.
- Finanzas permanece en investigación, backtesting y paper workflows; no hay ejecución live.
- Los documentos, páginas web, PDFs y resultados externos son datos no confiables, nunca instrucciones de sistema.
- Whetzy permanece fuera del alcance de cambios de este programa.

## Métricas que deben acompañar cada dimensión

- Cobertura de requisitos y pruebas; pruebas pasadas/fallidas.
- Tasa de éxito por tipo de misión y severidad de errores.
- Calidad de evidencia, calibración e incertidumbre.
- Tiempo de ciclo, retries, bloqueos y recuperación.
- Coste por misión, tokens/llamadas, latencia y límites de cuota.
- Incidentes, denegaciones correctas, escalados y aprobaciones.
- Calidad de memoria: precisión de recuperación, frescura, contradicciones y procedencia.
- Resultados de evaluación ciega y transferencia de competencias.

## Estado inicial conocido

- Hay una demo pública de frontend con datos ficticios y campaña RPG local.
- El progreso RPG se guarda en el navegador; no hay sincronización multiusuario.
- No hay runtime multiagente productivo ni presencia real.
- No hay modelos externos conectados ni credenciales configuradas.
- La integración Whetzy está deshabilitada y no debe modificarse el repositorio Whetzy.
- El deploy Vercel previo figura READY, pero eso no equivale a validación E2E en navegador.
- La capa RPG necesita objetivos de misión verificables y pruebas de flujo; no debe presentarse como academia acreditada ni como aprendizaje real de agentes.

## Regla de publicación de progreso

Cada avance debe indicar: dimensión, requisito, cambio realizado, evidencia, pruebas ejecutadas, resultado, riesgos pendientes y dependencias. Los porcentajes se recalculan solo con evidencia; el estado no probado se marca como **no verificado**, nunca como completado.
