# Bitácora de evolución de CAT-IA · EA1 a EP3

**Estudiantes:** Antonella Cuvertino y Miriam Hammami

**Asignatura:** ISY0101, Ingeniería de Soluciones con IA

**Docente:** Sebastián Ignacio Sánchez Morales
**Corte de esta bitácora:** 01/12/2026

Escribo esta bitácora desde mi perspectiva como estudiante para explicar cómo avanzamos con Miriam. Uso «sesión de trabajo» para ordenar los hitos que sí podemos respaldar con archivos y commits. No tengo una asistencia fechada de cada clase ni un registro completo de horas, por lo que no atribuyo estas sesiones a días de aula que no pueda acreditar. Las fechas indicadas son las que aparecen en Git o en las evidencias guardadas. Los documentos de cada etapa describen su estado en ese momento; el código actual incorpora correcciones posteriores.

## Sesión 1 · Planteamiento del caso (EA1, septiembre)

Partimos de la propuesta de un asistente para tickets de soporte. Definimos a **Nexo TI como una empresa ficticia**, porque no disponíamos de tickets ni políticas autorizadas de una organización real. El problema que quisimos resolver fue la clasificación y preparación de borradores que un operador pudiera revisar junto con las fuentes. Distinguimos desde el inicio el apoyo de la IA de una decisión empresarial: CAT-IA no envía respuestas, no cambia cuentas y no aprueba devoluciones.

Aprendí que el caso debía especificar qué datos estaban disponibles, qué supuestos eran simulados y cómo mediríamos resultados. Eso quedó en [la propuesta](01_propuesta_mejorada.md). El plan de cinco semanas allí es una planificación, no un registro de sesiones realizadas. Evidencia de cierre de EA1: commit `804c1cfe3d` del 08/09/2026; el 09/09 se completaron autoras, docente y fecha de entrega en los commits `268cef1dc0` y `8db9dfd61a`.

## Sesión 2 · Fuentes, RAG y trazabilidad (EA1)

Construimos siete procedimientos internos **simulados** y dos síntesis de guías públicas de Mozilla. En el [manifiesto](../data/sources.json) registramos origen, versión y hash. Implementamos carga, fragmentación y recuperación TF-IDF; el operador puede limitar `top_k` y elegir fuentes internas, externas o ambas. Comprendí que RAG recupera texto para responder una consulta: no vuelve a entrenar los pesos del modelo ni accede a cuentas de Gmail o Microsoft. El diagrama inicial está en [arquitectura EA1](arquitectura_ea1.mmd).

## Sesión 3 · Prompts y primera aplicación (EA1)

Comparamos las versiones [v1 a v3](../prompts/) y separamos las instrucciones del sistema de los tickets y documentos. En pruebas conocidas, v2 confundía el producto mencionado con la intención de la solicitud; v3 aclaró que cotizar soporte es una duda comercial. Integré esta lógica con FastAPI, la interfaz, Ollama local y una salida estructurada con citas. La política de prioridad SLA se calcula con reglas de código. Aprendí que una cita literal prueba procedencia, pero todavía no demuestra que todas las afirmaciones de la respuesta estén respaldadas.

## Sesión 4 · Pruebas y entrega de EA1 (08–09/09/2026)

Ejecutamos pruebas del software, del navegador y del modelo local sobre casos sintéticos. [Resultados EA1](../reports/RESUMEN_RESULTADOS.md) identifica por separado simulador y Ollama. El conjunto es pequeño y conocido; las cifras de clasificación no miden fidelidad general. Documentamos instalación, manual y defensa en los archivos `docs/01` a `docs/09`; conservamos [la presentación de EA1](../deliverables/presentacion_CAT-IA.pdf). Aprendí a no presentar un simulador como inferencia real ni una prueba de integración como validación de calidad.

## Sesión 5 · Agentes y memoria (EP2, hasta 11/10/2026)

Extendimos el prototipo a un agente con herramientas de búsqueda documental, consulta de SLA y generación/guardado de borradores. Añadimos memoria SQLite por `session_id`: tres intercambios recientes, resumen extractivo y registros de caso. Implementamos ReAct acotado para el modo individual y un equipo secuencial CrewAI como segundo modo. El commit `32e3a7bbb6` del 11/10/2026 marca esta integración. [Resultados EP2](../reports/EA2_RESULTADOS.md) conserva pruebas, proveedor y latencia de ese estado. Comprendí que autonomía significa elegir entre herramientas permitidas dentro de límites; la prioridad y el envío al cliente no deben quedar al criterio del LLM.

## Sesión 6 · Retroalimentación y corrección de EP2 (19–21/10/2026)

El docente reportó una consulta de cobro expresada como «me cobraron dos veces» que TF-IDF no recuperaba, contaminación de un hilo que pasó de factura a VPN y citas que no respaldaban la respuesta. Las fechas del 19/10 corresponden a las pruebas que él informó; nuestro commit de corrección fue `f4d4d79d08` del 21/10. Agregamos expansión léxica acotada, control de cambio de tema, revisión de coherencia entre respuesta y citas y pruebas de regresión. [Informe de retroalimentación](../reports/FEEDBACK_RESULTADOS.md). Aprendí a conservar el error como evidencia y a no atribuirlo solo al tamaño del modelo sin comparar modelos en el mismo experimento.

## Sesión 7 · Observabilidad EP3 (01/12/2026)

Instrumentamos el flujo con registros JSONL por paso. Un `trace_id` une una solicitud; `span_id` y `parent_span_id` permiten reconstruir el árbol. Registramos duración, tokens conocidos, CPU del proceso Python y tipos de error; el dashboard carga un JSONL local, filtra escenarios y permite localizar el span fallido. Se corrigió `generation_ms` para conservar la inferencia consumida aunque la validación rechace el borrador. El commit `7f8da7bc26` reúne esta entrega. En [hallazgos EP3](ep3_hallazgos.md) analizamos seis turnos Ollama de un conjunto de prueba pequeño y distinguimos fallos inyectados de un timeout real. Aprendí a leer la causa en la traza antes de afirmar qué ocurrió. El tiempo de generación medido desde la aplicación no equivale a CPU de Ollama.

## Sesión 8 · Privacidad y retención (EP3, 01/12/2026)

Vimos que ocultar un RUT con puntos no bastaba. Añadimos un filtro compartido para variantes de RUT, correo, claves y ciertos teléfonos; lo aplicamos antes del modelo y nuevamente al guardar mensajes, resúmenes y borradores. Las sesiones SQLite caducan por defecto 24 horas después de crearse y sus notas se eliminan con ellas. El commit `227341c2bd` y [la guía de privacidad](privacidad.md) muestran las pruebas. Entendí que filtrar patrones reduce exposición, pero no garantiza anonimización completa; cifrado y política de retención de copias necesitarían controles adicionales para una operación real.

## Sesión 9 · Revisión de los siete problemas docentes (EP3, 01/12/2026)

Contrastamos inyección de instrucciones, datos personales, tiempo de generación, falsas abstenciones por sinónimos, intención comercial, JSON recortado, autonomía y continuidad. Añadimos un control de entrada para instrucciones explícitas, validación de afirmaciones de aprobación financiera, vocabulario de «red privada» y «suplantación», prompt v5 y estados distintos para truncamiento y salida inválida. La [revisión detallada](revision_docente_EP3.md) explica qué ya estaba corregido y qué se añadió. El commit `f2662724e3` registra esta etapa. Las 85 pruebas automatizadas y los seis casos de interfaz pasaron; en un subconjunto real posterior de tres casos Ollama, dos tuvieron el estado y categoría previstos y la consulta «red privada» siguió retenida. Aprendí que una prueba de software correcta no equivale a calidad semántica perfecta del modelo.

## Sesión 10 · Preparación de defensa y entrega (estado actual)

Ordenamos la entrada del repositorio para que el docente encuentre el código, las pruebas y los entregables por etapa. En [la presentación EP3](presentacion_EP3_CAT-IA.pdf) explicamos arquitectura, fallos observados, correcciones y límites. El [guion](ep3_guion.md) y [recorrido de prueba](ep3_pruebas_en_clase.md) sirven para practicar una defensa individual con un archivo JSONL nuevo. La propuesta de ET está en [recomendaciones](recomendaciones.md): un chat con selección de fuentes y carga controlada de archivos, todavía sin implementar. Mi responsabilidad en la defensa es poder mostrar el recorrido completo y reconocer lo que el prototipo aún no resuelve.

## Qué cambió entre evaluaciones

| Etapa | Capacidades alcanzadas | Límite o siguiente pregunta |
|---|---|---|
| EA1 | Caso, RAG interno/externo, prompts, clasificación, citas, API e interfaz. | Las citas y los casos sintéticos no certificaban fidelidad. |
| EP2 | Herramientas, memoria por sesión, borradores persistidos y dos modos de orquestación. | Paráfrasis, contaminación de contexto y respaldo de respuestas requirieron correcciones. |
| EP3 | Trazas jerárquicas, métricas, importación JSONL, privacidad, retención y regresiones de seguridad/calidad. | La evaluación real es pequeña; la respuesta «red privada» aún puede rechazarse. La ET es propuesta. |

La documentación y parte de la revisión de calidad recibieron asistencia de Codex. Miriam y yo debemos revisar las puntuaciones de fidelidad y poder defender cada decisión y línea importante del proyecto. No presento los juicios asistidos como una evaluación humana independiente.
