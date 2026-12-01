# EP3 · Hallazgos verificables

Documentación: 01/12/2026. Evidencia de inferencia del 26/11/2026. Seis turnos sintéticos, tres escenarios, dos repeticiones. TF-IDF y qwen2.5:1.5b; sin cambiar el modelo entre casos.

## Métricas agregadas

Mediana: 118686.50 ms; p95: 166264.26 ms. Exactitud de categoría: 50.0%; consistencia de estado: 66.7%; trazas con excepción: 50.0%.

Las latencias proceden de las raíces instrumentadas, igual que el dashboard. El informe de ejecución también conserva el temporizador interno del agente, que excluye coordinación adicional.

faithfulness: 50.0% (n=3) · context_precision: 33.3% (n=3) · answer_relevancy: 16.7% (n=3)

Tríada revisada con asistencia de Codex, no validada independientemente por las estudiantes. Los fallos no se califican con cero ni uno por defecto: se excluyen con null. No extrapolar al tráfico real.

## Localización de fallas

- trace_id=7af6dde3-9ff8-46cf-9c63-a87560cee3bb; span_id=06987509-1217-45b5-8dd0-8daf02ecdab7; llm.generate; ReadTimeout; 121130.76 ms.

- trace_id=7af6dde3-9ff8-46cf-9c63-a87560cee3bb; span_id=9c16cd26-fcfe-48ad-9170-c4443c9899fa; tool_draft_response; ReadTimeout; 121481.81 ms.

- trace_id=a279a39a-9567-46a8-83c9-36d940ef6ea6; span_id=81bc03f9-bdbf-4e25-b0b2-48ee13114436; tool_search_knowledge_base; ConnectError; 43.12 ms.

- trace_id=9ddf9f65-bf10-4ea6-9179-ec92798d5107; span_id=ce3a16d4-c033-41b1-aa22-284770bfc90c; tool_search_knowledge_base; ConnectError; 2.76 ms.

## Interpretación

El ReadTimeout de llm.generate es más profundo que el error propagado en tool_draft_response. No son dos incidentes independientes. Los ConnectError de búsqueda son fallos inyectados identificados en el evaluador. Tres trazas con excepción no equivalen a tres caídas reales del servicio.

Las dos preguntas ambiguas produjeron respuestas repetidas sobre Firefox sin que el usuario lo mencionara: consistencia no implica relevancia. La respuesta típica pide el número de factura pero adelanta una corrección sin la condición de revisión de INT-FAC.

## Propuestas vinculadas

Solicitar aclaración ante preguntas sin referente: mejorar relevancia frente al 0 observado en las dos respuestas ambiguas. Cachear embeddings y medir por etapa: reducir p95 sin ocultar timeouts. Chat con selección documental y carga controlada en ET: mejorar precisión de contexto frente a 0 en las consultas ambiguas y controlar contaminación entre casos. Las metas son hipótesis, no resultados logrados.

## Validación

Pruebas de software: reports/tests_ep3.xml. Navegador: reports/browser_ep3.json. La captura docs/ep3_dashboard.png procede de cargar el JSONL real mediante el selector. CPU es del proceso Python, no del servidor Ollama.
