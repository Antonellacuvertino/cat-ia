# Guion de interpretación de registros EP3

**Archivos analizados:** `miriam.jsonl` y `antonella.jsonl`, recibidos el 02/12/2026. **Uso:** práctica individual de Antonella Cuvertino y Miriam Hammami. Este guion resume metadatos de las trazas; no incorpora los JSONL originales ni reproduce el contenido personal de los tickets.

## Cómo comienzo la explicación

«Un archivo JSONL guarda un paso de ejecución por línea. Agrupo los pasos por `trace_id`: así obtengo un turno. `span_id` identifica un paso y `parent_span_id` indica qué paso lo llamó. Primero miro el estado final de la raíz, después el span fallido más profundo. Una raíz con `status=ok` significa que el programa terminó de forma controlada; el resultado de negocio puede seguir siendo `provider_error` o `evidence_mismatch`».

En el dashboard cargo cada archivo por separado. Confirmo **1 turno y 3 spans** para Miriam, o **1 turno y 8 spans** para Antonella. No mezclo sus cifras ni las comparo como muestras de rendimiento: cada archivo contiene una sola consulta.

## Miriam · HTTP 404 durante la planificación

**Qué veo:** `trace_id` empieza por `0a581730`. La raíz `turn` dura **215,0 ms** y termina con resultado `provider_error`, categoría `No determinado` y sin citas. `guard.input` termina bien. El span `llm.plan` (`s3`) falla tras **199,3 ms** con `HTTPStatusError`: el servidor devuelve **404** para `/api/chat` en `127.0.0.1:11434`. No aparecen búsqueda RAG, política SLA ni generación de borrador. Ningún span informa consumo de tokens: el valor es **desconocido**, no cero comprobado.

**Lo que digo:** «La consulta se detuvo cuando el agente intentó pedir al modelo la siguiente acción. El error más profundo está en `llm.plan`, no en la base documental. El HTTP 404 indica que la URL o el recurso solicitado no se encontró. Puede deberse al puerto, al servicio que responde o al nombre del modelo; este registro no distingue por sí solo cuál de esas causas ocurrió. Como no hubo plan válido, CAT-IA devolvió `provider_error` y no inventó una respuesta».

**Corrección viable:** comprobar `OLLAMA_URL`, consultar `/api/tags` en el mismo puerto, verificar que `qwen2.5:1.5b` esté disponible y repetir una consulta de prueba. En este proyecto la instalación portátil configurada usa **11435**; el archivo muestra **11434**. Esa diferencia es una pista concreta, no una prueba definitiva de la causa en el equipo donde se generó el registro.

## Antonella · la respuesta se retuvo por sus citas

**Qué veo:** `trace_id` empieza por `e2bb47ee`. La raíz `turn` dura **12.283,2 ms** y termina con `evidence_mismatch`, categoría mostrada `No determinado` y sin citas aceptadas. La consulta trataba de una VPN que no conecta; omito los datos personales presentes en el campo `input` del archivo original.

El primer `llm.plan` tarda **4.760,1 ms**. `tool_search_knowledge_base` termina correctamente en **14,3 ms** y recupera **un fragmento: `INT-NET:0`**. El segundo `llm.plan` tarda **356,9 ms**. `llm.generate` termina en **7.118,0 ms**, con **1.464 tokens de entrada y 294 de salida**. `guard.output` (`s8`) rechaza el borrador en **1,6 ms** con `EvidenceMismatch`: las citas elegidas no contienen una señal del tema detectado. El error también aparece en su padre `tool_draft_response` (`s6`), que dura **7.122,9 ms**. Son **dos spans que informan una misma retención**, no dos fallas independientes. Sumando las llamadas al modelo con contadores disponibles, el turno registra **1.891 tokens de entrada y 314 de salida**.

**Lo que digo:** «Aquí el problema no fue falta de documento ni caída del modelo. CAT-IA recuperó el procedimiento de conectividad, el LLM generó un candidato y la validación lo retuvo porque las citas seleccionadas no mostraban una señal suficiente de VPN. Por eso el resultado final es `evidence_mismatch`: un operador debe revisar la evidencia y la respuesta antes de usarla. La generación consumió unos 7,1 segundos; no sumo esos 7,1 a los 7,12 segundos de `tool_draft_response` porque el segundo span contiene al primero».

**Qué no puedo afirmar:** el JSONL no conserva la cita candidata completa en la vista de metadatos. No puedo demostrar solo con este registro si el LLM escogió una oración irrelevante del documento o si la heurística fue demasiado estricta. Ambas son hipótesis verificables.

**Corrección viable:** reproducir el caso en un entorno de prueba, inspeccionar la cita candidata de forma protegida, elegir una oración del procedimiento que respalde el paso propuesto y agregar una prueba de regresión. Mejorar la validación de paráfrasis cuando esté justificada por evidencia; no desactivar `guard.output` para forzar un borrador.

## Qué significan las tarjetas del dashboard

- En **cada archivo** hay un solo turno. Su mediana y su p95 coinciden con la duración de ese turno; esos percentiles no describen la rapidez habitual del sistema.
- En **cada archivo** el indicador «trazas con error» muestra 100 % porque ese único turno contiene al menos un span fallido. No es una tasa de errores de producción.
- Para Miriam, el panel puede mostrar `0 / 0` tokens conocidos y `0/3` spans con tokens. Se interpreta como **sin contadores disponibles**, no como prueba de consumo nulo.
- Para Antonella, los tokens conocidos son `1891 / 314` y hay `3/8` spans con contadores. Los otros pasos no son llamadas al modelo o no informan ese dato.
- Exactitud de categoría, consistencia entre repeticiones, fidelidad, precisión de contexto y relevancia quedan **sin evaluación**: los archivos no incluyen etiquetas esperadas ni revisión de calidad.

## Privacidad que debo mencionar

El archivo original de Antonella contiene **nombre y dirección en `input`**. No los repito ni los incluyo en este PDF. El dashboard de CAT-IA importa una proyección de metadatos y no muestra esos campos, pero **el JSONL original sí los conserva**. Antes de compartir registros nuevos, hay que redactar los datos en el origen de la exportación y revisar el archivo. No atribuyo esa exposición automáticamente al logger actual de CAT-IA sin confirmar qué versión o herramienta produjo el archivo.

## Respuesta breve si me piden comparar ambos casos

«Miriam tiene un fallo de infraestructura o configuración en la llamada de planificación: HTTP 404 antes de recuperar documentos. Antonella sí recupera `INT-NET:0` y genera un borrador, pero el control de citas lo retiene por falta de coherencia temática. En ambos casos la raíz terminó controladamente y no hay respuesta aprobada para enviar. La corrección de Miriam empieza por comprobar URL y modelo; la de Antonella por revisar la cita y la heurística con una prueba reproducible. Un único turno por archivo no permite sacar conclusiones generales de rendimiento o calidad».

## Preguntas probables del docente

**¿Por qué `turn` está `ok` si hubo un error?** Porque el agente capturó la excepción y entregó un estado final. El span hijo conserva la causa técnica real.

**¿Miriam tuvo un `ConnectError`?** No. Su traza registra `HTTPStatusError` con respuesta 404. Hubo respuesta HTTP; no debo cambiarle el nombre al error.

**¿Antonella no encontró información?** Sí encontró un fragmento (`INT-NET:0`). El problema apareció después, al validar las citas del borrador.

**¿Puedo afirmar que el validador se equivocó?** No solo con este JSONL. Falta revisar la cita candidata y repetir el caso en una prueba controlada.

**¿Qué haría con los datos personales del archivo?** No compartir el JSONL original; exigir redacción antes de registrar/exportar y verificar que las copias existentes también se gestionen según la política aplicable.
