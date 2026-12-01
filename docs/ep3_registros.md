# EP3 · Observabilidad y contrato JSONL v1

ISY0101 · Ingeniería de Soluciones con IA. Antonella Cuvertino y Miriam Hammami. Docente Sebastián Ignacio Sánchez Morales. Documentación actualizada el 01/12/2026; ejecuciones reales conservadas del 26/11/2026. La ET es propuesta, no implementación.

## Inicio y escenarios

Ejecuta iniciar.bat y abre http://127.0.0.1:8000/ep3, también accesible desde la barra lateral del agente. El dashboard usa HTML/CSS/JavaScript y FastAPI existentes: no necesita instalar Streamlit. Ejecutar con Python de .venv: python -m scripts.evaluate_ep3 --provider demo u ollama. Ollama requiere el servidor y qwen2.5:1.5b. El evaluador usa TF-IDF para mantener constante la comparación y dos repeticiones de tres escenarios: consulta típica, consulta ambigua sin antecedentes y ConnectError inyectado en recuperación. El fallo inyectado prueba reacción a una dependencia fallida, no demuestra una caída real.

Los archivos ep3_demo*.json* y ep3_ollama*.json* separan proveedores. ep3_traces.jsonl es la muestra publicada con anotaciones de revisión. scripts.review_ep3 incorpora únicamente etiquetas de trace_id conocidos; una nueva ejecución queda sin evaluación semántica hasta revisarla. No modificar etiquetas para forzar una buena nota.

## Arquitectura

Interfaz → ConversationAgent (span turn) → planificador (llm.plan) → herramientas (spans tool_search_knowledge_base, tool_check_sla_policy y tool_draft_response) → generación (llm.generate) → validación y persistencia. Las excepciones se registran antes de convertirse en una salida controlada. El adaptador CrewAI añade llm.crew y los embeddings su span propio. Las llamadas que no consumen modelo mantienen tokens null.

El decorador catia/telemetry.py registra latencia inclusive mediante perf_counter y CPU del proceso Python mediante process_time. ContextVar separa solicitudes; ToolContext conserva el padre al pasar a threads de CrewAI. Se escribe una línea al terminar cada span bajo lock del proceso. Se recomienda un único worker: no se afirma bloqueo entre procesos ni retención automática.

generation_ms ahora se acumula en finally alrededor de la generación, antes de validar citas/tema. No incluye escritura posterior. Un rechazo no convierte la inferencia consumida en cero.

Después de buscar, ReAct puede elegir consultar SLA o redactar; la prioridad final se calcula siempre mediante política determinista. Hay máximo tres herramientas y no se repiten. La ventana persiste tres intercambios por session_id; la búsqueda incorpora hasta tres antecedentes del segmento temático reciente. No se añade una clase de memoria obsoleta solo por su nombre. La detección temática sigue siendo heurística y no garantiza continuidad ilimitada.

Actualización docente: `guard.input` registra el bloqueo previo de instrucciones conocidas; `guard.output` agrupa validación de citas, tema y afirmaciones financieras. Un guard fallido puede ser una protección correcta, no indisponibilidad del servicio. El generador informa opcionalmente `done_reason` y `output_budget`. El estado `generation_truncated` requiere la señal `length`; JSON inválido sin ella no prueba por sí solo agotamiento de tokens. Prompt conversacional activo: v5.

## Contrato de registros

Cada línea UTF-8 de runtime/traces.jsonl es un objeto:
- schema_version: 1.
- trace_id: identificador del turno; span_id: identificador único del paso dentro de la traza.
- parent_span_id: identificador del padre o null en la única raíz.
- name: nombre del componente; scenario: etiqueta de escenario.
- started_at: fecha UTC ISO 8601; latency_ms: duración no negativa.
- tokens_in, tokens_out: enteros no negativos o null si desconocidos/no aplicables.
- ok: boolean de ejecución del span; error_type y error_message: textos o null.
- process_cpu_ms: CPU del proceso Python durante ese intervalo, no CPU ni RAM del servidor Ollama.
- Campos opcionales: count en búsqueda, status de negocio en raíz/herramienta, provider/model, category/expected_category, evaluation_case/repetition, quality y quality_method.

quality contiene faithfulness, context_precision y answer_relevancy entre 0 y 1, o null. review_evidence explica afirmaciones y criterio. Las anotaciones no se crean automáticamente para registros nuevos. La carga no exige etiquetas de calidad; muestra Sin evaluación si faltan.

Los hijos pueden aparecer antes del padre: el árbol usa identificadores, no orden de líneas. Una traza tiene una raíz; no se suman tiempos de padres e hijos. status=draft no garantiza calidad; status=provider_error puede convivir con ok=true en la raíz porque el flujo capturó el error. El hijo conserva ok=false y la causa real.

El dashboard también acepta el formato de exportación observado en `catia_pruebas30.jsonl` del docente: `ts` → `started_at`, `duration_ms` → `latency_ms`, `status=ok/error` → `ok`, `input_tokens/output_tokens` → `tokens_in/tokens_out`. En la raíz, `output.status` y `output.category` son el resultado de negocio. Se importa una proyección de metadatos; los campos completos `input` y `output` no pasan a la visualización. Como este formato no incluye escenario, categoría esperada, grupos de repetición ni revisión de calidad, esas métricas quedan sin evaluación. [Lectura del archivo docente](ep3_lectura_archivo_docente.md).

count=0 con ok=true significa búsqueda sin evidencia. ConnectError es el nombre real de httpx; ConnectionError corresponde al error de Python cuando aplica. ReadTimeout significa que se agotó la espera de lectura. El tipo por sí solo no prueba falta de memoria o caída del servidor.

## Carga del archivo del docente

Usar Cargar archivo de spans o Abrir evidencia incluida. El navegador procesa hasta 10 MB, 20000 spans y 100 niveles por traza; el archivo no se sube, no se guarda en backend y no se indexa en el RAG. Se rechazan versiones desconocidas, JSON roto, fechas inválidas, tokens/duraciones inválidos, duplicados, ciclos y padres ausentes. Las trazas parciales deben exportarse completas. Los mensajes se muestran con textContent, nunca ejecutando HTML.

Seleccionar escenario y trace_id. El diagnóstico identifica el span fallido más profundo. Si hay varias ramas fallidas, inspeccionar todas: el primer span mostrado no demuestra que sea la única causa.

## Cálculo e interpretación

Mediana/p95: interpolación lineal de latencias de raíces, por filtro. Error técnico: turnos con algún span ok=false / total de turnos, sin contar varias veces una excepción propagada. Tokens: suma de valores conocidos; null no es cero. La cobertura se informa por spans y las llamadas con timeout pueden tener consumo no recuperado. No afirmar costo monetario ni tokens totales completos si falta cobertura.

Exactitud de categoría: coincidencias con expected_category / raíces etiquetadas, incluyendo abstenciones. Consistencia de estado: grupos evaluation_case con dos o más repeticiones cuyo status coincide / grupos repetidos. No es consistencia semántica: una respuesta irrelevante puede repetirse de forma consistente.

Tríada: fidelidad = afirmaciones respaldadas / afirmaciones evaluadas; precisión de contexto = fragmentos relevantes / fragmentos recuperados (variante por documento, no average precision de RAGAS); relevancia = rúbrica 0 (no responde), 0,5 (parcial), 1 (responde). Se promedian solo los casos evaluables, indicando n. Las abstenciones por fallo no reciben una fidelidad perfecta: quedan null.

Las tres respuestas guardadas se revisaron con asistencia de Codex el 01/12/2026, no por un juez humano independiente ni mediante RAGAS. Las estudiantes deben validar los juicios y sus denominadores. Se conserva evidencia de cada anotación en ep3_ollama_evaluation.json. Es una regresión pequeña y conocida, no generalización.

## Seguridad y uso responsable

Pydantic limita a 4000 caracteres; rol system separado de entradas/documentos; catálogo permitido; revisión humana obligatoria. El logger omite ticket/borrador y sanea correo, RUT, claves etiquetadas, tokens y Bearer. La redacción es parcial; revisar una exportación antes de compartirla. Los datos de demostración son ficticios.

CATIA_REQUESTS_PER_MINUTE (20 por defecto) limita análisis por proceso en una ventana de 60 segundos; devuelve 429/Retry-After. Es una protección local, no cuotas distribuidas. Las pruebas de entrada, PII, aislamiento, herramientas y rate limit están en tests/. Consultar reports/tests_ep3.xml para el resultado ejecutado.

El archivo importado puede contener datos personales ajenos: mantenerlo local y no compartir capturas sin revisión. runtime está excluido de Git. Las trazas no tienen eliminación automática; el historial SQLite sí tiene caducidad absoluta (24 horas por defecto), con borrado de sesión y borradores al acceder, al arrancar y cada minuto mientras la API está encendida. Se filtran de nuevo mensajes y respuestas al persistir y se refiltra el historial anterior al iniciar. Ver [privacidad.md](privacidad.md) para alcance y límites. En producción se requiere definir finalidad, permisos, consentimiento/base jurídica aplicable, retención de copias y revisión normativa. No se certifica cumplimiento legal.

## Evidencia y límites

Ver docs/ep3_hallazgos.md, docs/ep3_dashboard.png y reports/browser_ep3.json. Los recursos medidos son tokens y CPU del proceso del agente: no se midió RSS ni CPU propia del proceso Ollama; no atribuirle esas cifras. Las pruebas de interfaz y software no sustituyen validación independiente de calidad. El dashboard ET solo presenta el alcance propuesto.

## Referencias

Pauta EP3_ISY0101_Estudiante-1.pdf proporcionada por la estudiante. Frameworks y versiones en requirements.txt y requirements-ea2.txt. Instrumentación propia basada en contextvars y time de Python 3.12; JSON Lines: https://jsonlines.org/; API Ollama: https://docs.ollama.com/api/chat. No se afirma uso de LangSmith/RAGAS en esta implementación.
