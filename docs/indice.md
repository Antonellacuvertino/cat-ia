# Índice para revisar CAT-IA

Comienza por la [bitácora EA1–EP3](bitacora_evolucion_EA1_EP3.md): describe las sesiones de trabajo reconstruidas desde commits y evidencias. Luego abre la [presentación EP3](presentacion_EP3_CAT-IA.pdf), el [recorrido de prueba](ep3_pruebas_en_clase.md) y la [lectura del JSONL del docente](ep3_lectura_archivo_docente.md). El código actual está en `catia/`, `web/` y `prompts/v5.txt`.

| Material | EA1 | EP2 | EP3 actual |
|---|---|---|---|
| Propuesta y diseño | [Propuesta](01_propuesta_mejorada.md), [informe](02_informe_tecnico.md), [arquitectura](arquitectura_ea1.mmd) | [Arquitectura, memoria y agentes](03_agentes_ea2.md) | [Registro JSONL](ep3_registros.md), [privacidad](privacidad.md), [revisión docente](revision_docente_EP3.md) |
| Presentación | [PDF](../deliverables/presentacion_CAT-IA.pdf) | [PDF](presentacion_EA2_CAT-IA.pdf) | [PDF](presentacion_EP3_CAT-IA.pdf), [contenido editable](15_presentacion_ep3.md) |
| Evidencia | [Resultados](../reports/RESUMEN_RESULTADOS.md) | [Resultados](../reports/EA2_RESULTADOS.md), [retroalimentación](../reports/FEEDBACK_RESULTADOS.md) | [Hallazgos](ep3_hallazgos.md), [pruebas](../reports/tests_ep3.xml), [trazas para importar](../reports/review_ollama_traces.jsonl) |
| Defensa | [Guía EA1](05_guia_defensa.md) | [Guion EP2](11_guion_clase_ea2.md) | [Guion EP3](ep3_guion.md), [pruebas en clase](ep3_pruebas_en_clase.md), [interpretación de dos trazas](../deliverables/guion_interpretacion_miriam_antonella_EP3.pdf) |

Los archivos `docs/01` a `docs/09` y la documentación EP2 son **fotografías históricas** de esas entregas. Sus referencias a prompts v3/v4 o a funciones pendientes corresponden a esa etapa. La implementación actual usa v5 en el agente conversacional y está explicada en EP3. Se conservan los resultados originales, incluso los fallos, para que la evolución pueda comprobarse.

Las instrucciones del asistente en `prompts/v1.txt` a `v5.txt` son un componente evaluable del producto. El repositorio no incluye archivos de instrucciones para asistentes de desarrollo, conversaciones de NotebookLM, credenciales ni `.env`. Las puntuaciones de calidad asistidas por Codex están identificadas como tales y requieren revisión independiente de las estudiantes.
