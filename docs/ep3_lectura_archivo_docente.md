# EP3 · Cómo interpreté el archivo del docente

Analicé `catia_pruebas30.jsonl` en mi equipo. No incorporé ese archivo al repositorio: sus campos `input` y `output` pueden contener contenido de tickets. El dashboard ahora reconoce su formato (`ts`, `duration_ms`, `status`, `input_tokens`, `output_tokens`) y muestra solo metadatos necesarios para la trazabilidad. El formato propio de CAT-IA v1 sigue admitido.

## Qué ocurrió al cargarlo

La versión anterior del dashboard exigía `schema_version`, `scenario`, `latency_ms` y `ok`, campos que este archivo no contiene. La carga fallaba, pero quedaban a la vista las métricas del archivo cargado antes. Por eso la captura de seis turnos, mediana 118686,5 ms y fidelidad 50% **no describía el archivo del docente**. Se corrigió la carga y se limpian los resultados anteriores si un archivo es inválido.

## Cifras que sí corresponden a este archivo

| Indicador | Resultado | Lectura |
|---|---:|---|
| Turnos | 9 | Nueve raíces `ConversationAgent.run`, una por consulta. |
| Spans | 46 | Pasos registrados bajo esas raíces. |
| Mediana | 7046 ms | La mitad de los turnos tardó aproximadamente 7,05 s o menos. |
| p95 interpolado | 41139,4 ms | Resume el extremo lento de esta muestra pequeña; no es una garantía de servicio. |
| Trazas con error | 2/9 = 22,2% | Dos turnos contienen un span `status=error`. La raíz quedó `ok` porque el agente capturó el fallo y devolvió `provider_error`. |
| Resultado de negocio | 7 `draft`, 2 `provider_error` | `draft` significa borrador producido; no garantiza una respuesta correcta. |
| Tokens conocidos | 11595 entrada / 1879 salida | Suma de valores registrados en 14 de 46 spans, principalmente llamadas al modelo. `null` no equivale a cero. |
| Exactitud de categoría | Sin evaluación | Hay categoría producida, pero no `expected_category` para compararla. |
| Consistencia de estado | Sin evaluación | No hay etiquetas `evaluation_case` y repeticiones para agrupar los turnos. |
| Fidelidad, precisión de contexto y relevancia | Sin evaluación | El archivo no incluye una revisión semántica (`quality`). No se puede inferir de las citas ni de `draft`. |

Las siete búsquedas registradas devolvieron 1, 1, 2, 1, 4, 1 y 2 fragmentos. Eso confirma recuperación en esos turnos, pero no demuestra que los fragmentos fueran pertinentes ni que las respuestas estuvieran respaldadas.

## Cómo diagnosticar los dos errores

1. En **Trazabilidad**, selecciono el `trace_id` que comienza por `1e0a5295`. El span más profundo con error es `select_action`, `span_id=s2`, `ReadTimeout`, 60210 ms. La planificación agotó el tiempo de espera antes de invocar la búsqueda. No concluyo que la base documental falló.
2. Selecciono el `trace_id` que comienza por `0b2fb262`. El span fallido es `select_action`, `span_id=s2`, `ConnectError`, 2234 ms. La conexión requerida por esa selección no se estableció. El registro no permite afirmar por sí solo si la causa fue servidor apagado, red u otra condición.

En ambos turnos el agente terminó con `provider_error`; el `ok` de la raíz significa que **la excepción fue controlada**, mientras el span hijo conserva el error real. Para explicar una falla, primero leo el span fallido más profundo, luego el estado final de la raíz.

## Qué diría en la defensa

> «El archivo del profesor tiene nueve consultas y 46 pasos. Dos consultas terminaron en `provider_error`: una por `ReadTimeout` y otra por `ConnectError` en `select_action`, antes de buscar documentos. Los otros siete turnos produjeron borradores. La mediana fue 7,05 segundos y el p95 interpolado 41,14 segundos, afectado por una espera de 60 segundos. El archivo no trae categorías esperadas ni evaluación de calidad, así que no puedo afirmar exactitud, fidelidad o relevancia a partir de él. Revisaría los borradores y las citas por separado».

Al cargar otro archivo, confirmo el texto **«Archivo cargado: 9 turnos y 46 spans»** antes de interpretar las tarjetas. La carga se realiza en el navegador; no añade documentos al RAG.

El importador tiene una comprobación reproducible con dos formatos y un archivo inválido: `node tests/check_ep3_dashboard_import.js`. Usa un ejemplo sintético, no el archivo privado del docente.
