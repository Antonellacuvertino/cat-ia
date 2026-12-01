# Recomendaciones EP3 · Implementación reservada para ET

Las mejoras siguientes son propuestas; no se implementa un chat nuevo ni carga de documentos en EP3.

## Evidencia disponible

reports/feedback_real.json registra P1a, P1b y P2 como draft y P3 como evidence_mismatch: 3/4 consultas terminaron en borrador y 1/4 se retuvo en esa regresión conocida. No es una tasa de producción. La comparación allí guardada muestra que TF-IDF original no recuperó fragmentos para «me cobraron dos veces»; la expansión sí recuperó INT-FAC. El modo híbrido sin expansión tampoco ubicó INT-FAC entre los cuatro primeros en ese caso. No afirmar superioridad general de embeddings.

Los informes reports/ep3_demo_evaluation.json y ep3_ollama_evaluation.json se generan al ejecutar escenarios. Sus cifras deben leerse junto al proveedor y a los spans, no mezclarse como si todos fueran inferencias reales.

### Baseline EP3 observado

La ejecución Ollama del 26/11/2026 contiene seis turnos (tres escenarios, dos repeticiones). La raíz de los spans mide mediana **118686,5 ms** y p95 **166264,3 ms**. Exactitud de categoría: **50%**; consistencia de estado entre repeticiones: **66,7%**. Tres de seis trazas contienen errores: dos son conexiones fallidas **inyectadas** y una es un timeout real. No es una tasa de indisponibilidad de producción.

La revisión asistida de tres borradores arroja fidelidad **50%**, precisión de contexto **33,3%** y relevancia **16,7%**; está pendiente la validación independiente de Antonella y Miriam. Las respuestas fallidas quedan como `null`, fuera del promedio. Los criterios y afirmaciones revisadas están en `reports/ep3_ollama_evaluation.json`; los identificadores de spans están en [Hallazgos EP3](ep3_hallazgos.md).

| Mejora propuesta para ET | Evidencia que la motiva | Métrica y experimento de aceptación propuesto |
|---|---|---|
| Ampliar la aclaración interactiva; EP3 ya añadió una puerta básica de dominio | `c6e524c8-9a00-4911-a0b4-1ee10af127f1` y `9f056852-f4cc-4677-bedf-e05fc82b6b28`: respuestas sobre Firefox a una pregunta genérica; relevancia 0 | Relevancia: superar el baseline de esos casos y acertar al menos 8/10 consultas ambiguas nuevas, revisadas por ambas estudiantes. |
| Chat con selección de documentos por caso y carga validada | En esas dos trazas, precisión de contexto 0; en EP2 hubo contaminación factura/VPN | Precisión de contexto: meta experimental ≥80% sobre 20 consultas etiquetadas, sin reducir fidelidad y sin recuperar archivos de otra sesión. |
| Validar afirmaciones y condiciones de la respuesta | `048481f8-5381-4458-8ca2-e058dc223d68`: se adelanta una corrección que depende de revisión | Fidelidad: meta ≥90% en un conjunto nuevo de 20 respuestas, con revisión independiente y registro de desacuerdos. |
| Comparar presupuesto de salida y número de llamadas del planificador | `7af6dde3-9ff8-46cf-9c63-a87560cee3bb`: `ReadTimeout` en `llm.generate`; p95 global 166264,3 ms | Medir p95 en ≥30 turnos sin fallos inyectados antes/después; objetivo reducirlo 20% sin degradar calidad. No aumentar el timeout como única “optimización”. |

Estas metas no están logradas. La muestra de seis turnos sirve para diagnóstico; hace falta ampliar y separar escenarios antes de afirmar una mejora general. Las propuestas no se implementan en EP3.

## Propuesta ET: asistente conversacional con selección documental

Problema observado: el cambio de factura a VPN contaminó el hilo y provocó retención del borrador. Propuesta: conversación con delimitación de caso visible, confirmación de cambio de tema y selección explícita de archivos autorizados. Métricas objetivo: aumentar relevancia de respuesta y precisión de contexto; reducir proporción de evidence_mismatch sin reducir fidelidad. Meta experimental propuesta, no lograda: reducir a la mitad las retenciones en un conjunto nuevo etiquetado manteniendo fidelidad igual o mayor que el baseline.

Carga de archivos: permitir formatos y tamaños definidos, validar contenido y tipo, registrar hash/origen/versión, separar documentos por sesión o usuario y permitir eliminar/reindexar. El archivo cargado es dato no confiable: nunca instrucciones system. Comparar consultas idénticas antes y después de seleccionar archivos. Medir precisión de contexto, fidelidad y tasa de consultas resueltas; el número de archivos cargados no mide calidad.

## Recuperación

Comparar un modelo de embeddings multilingüe, expansión controlada y reranking sobre paráfrasis nuevas con etiquetas. Métricas: precisión de contexto y recall, junto con p95. Una mejora de recall no justifica aceptar afirmaciones sin respaldo. Decisión futura basada en experimento, no en tamaño o popularidad del modelo.

## Latencia y costos

Instrumentar todas las llamadas y medir proceso Ollama antes de optimizar. Proponer caché de embeddings por hash y evitar consultas redundantes. Métricas objetivo: p95 de recuperación, tokens por turno y memoria del servidor; verificar que resultados no se mezclen entre usuarios. No prometer ahorro porcentual sin baseline completo.

## Seguridad

Implementado: límite de entrada, redacción de PII en logs, separación de roles, revisión humana, rechazo de herramientas desconocidas, límite de solicitudes por proceso y carga JSONL solo local. Tests en tests/test_ep3.py comprueban jerarquía, excepción, duración y redacción; los resultados están en reports/tests_ep3.xml.

Actualización de privacidad: ya se implementaron un filtro común antes del modelo y al persistir mensajes/respuestas, refiltrado del historial anterior y caducidad absoluta de sesiones SQLite con sus borradores (24 horas por defecto). Pruebas y limitaciones en [privacidad.md](privacidad.md). No es anonimización completa ni cifrado.

Para producción se requieren autenticación, permisos por documento, límites de tasa coordinados entre procesos, gestión de retención de copias y trazas y revisión normativa específica. Son requisitos pendientes, no certificaciones. El dashboard ET permanecerá como apartado de propuesta hasta autorización de desarrollo del examen.
