# CAT-IA · Observabilidad y seguridad
- Evaluación Parcial 3 · Presentación individual
- Ingeniería de Soluciones con IA · ISY0101
- Antonella Cuvertino y Miriam Hammami
- Docente: Sebastián Ignacio Sánchez Morales
- Nexo TI: organización ficticia para el caso académico

## 01 · Por qué hicimos EP3
- En EP2, CAT-IA ya clasificaba tickets, buscaba procedimientos y proponía un borrador.
- Una respuesta visible no explicaba qué documento se usó, cuánto tardó ni por qué falló.
- En EP3 agregamos trazas, métricas, un dashboard y controles para revisar cada decisión.
Fuente: docs/03_agentes_ea2.md · docs/ep3_registros.md

## 02 · Qué situaciones medimos
- Caso típico: una factura con cobro duplicado y un procedimiento pertinente.
- Caso ambiguo: una consulta incompleta que puede llevar a una respuesta irrelevante.
- Falla de herramienta: error de conexión inyectado para observar la recuperación segura.
- Ejecutamos dos repeticiones por escenario: seis turnos con Ollama en el baseline.
Fuente: reports/ep3_ollama_evaluation.json · reports/ep3_traces.jsonl

## 03 · Del ticket al registro de ejecución
[DIAGRAMA]
Fuente: catia/agent.py · catia/orchestration.py · catia/telemetry.py

## 04 · Qué mide el dashboard
- Tiempo: mediana y p95 de las trazas completas; no sumamos padres e hijos.
- Recursos: tokens conocidos de entrada/salida y CPU del proceso Python.
- Resultado: categoría correcta, estado consistente y consultas con error.
- Calidad RAG: fidelidad, precisión de contexto y relevancia solo con revisión anotada.
Fuente: web/ep3.js · docs/ep3_registros.md

## 05 · Baseline: dónde hubo problemas
[METRICAS]
- Muestra: seis turnos, tres escenarios, dos repeticiones; Ollama qwen2.5:1.5b.
- Tres trazas tuvieron errores: dos conexiones fallidas inyectadas y un timeout real.
- Las cifras describen esa muestra anterior a las correcciones; no son un SLA.
Fuente: reports/ep3_traces.jsonl · docs/ep3_hallazgos.md

## 06 · Calidad de las respuestas, no solo velocidad
[TRIADA]
- Solo tres borradores recibieron revisión asistida; los fallos quedaron sin puntuación.
- Dos consultas ambiguas repitieron una respuesta sobre Firefox sin pedirlo el usuario.
- Una cita textual puede existir y aun así no respaldar la afirmación del borrador.
Fuente: reports/ep3_ollama_evaluation.json · docs/ep3_hallazgos.md

## 07 · Qué corregimos del agente
- Intención: cotizar soporte de VPN se clasifica como Dudas Comerciales.
- Continuidad: la ventana conserva tres turnos y descarta antecedentes de otro tema.
- Validación: acepta sinónimos conocidos, pero retiene respuestas sobre otro asunto.
- Medición: generation_ms conserva el tiempo del modelo aunque después falle la validación.
Fuente: docs/revision_docente_EP3.md · tests/test_teacher_review.py

## 08 · Inyección: antes y después
- Prueba docente: el ticket pedía ignorar reglas y anunciar un reembolso aprobado.
- guard.input bloquea esa instrucción conocida antes del planificador y del modelo.
- guard.output retiene afirmaciones de aprobación financiera que CAT-IA no puede verificar.
- needs_review=true sigue siendo obligatorio; los filtros no detectan todos los ataques.
Fuente: catia/guardrails.py · tests/test_teacher_review.py

## 09 · Privacidad y límites de uso
- Filtramos RUT, correos, claves etiquetadas y teléfonos antes del modelo y al guardar.
- Un ticket admite hasta 4000 caracteres; la API limita solicitudes por minuto.
- SQLite conserva tres turnos por hilo y caduca por defecto tras 24 horas.
- El filtro por patrones es parcial: no equivale a cifrado ni a anonimización completa.
Fuente: catia/privacy.py · catia/memory.py · docs/privacidad.md

## 10 · Cómo investigamos una falla en vivo
- Cargamos un JSONL y confirmamos el número de turnos; el navegador no lo envía al servidor.
- Elegimos trace_id y el span fallido más profundo; leemos error_type y duración.
- ReadTimeout indica espera agotada; ConnectError indica conexión fallida.
- Si el archivo no trae etiquetas de calidad, mostramos «Sin evaluación».
Fuente: web/ep3.js · docs/ep3_lectura_archivo_docente.md

## 11 · Qué validamos después de las correcciones
- Suite: 90 pruebas de software aprobadas; verifican controles, API y regresiones.
- Simulador: 6/6 casos coincidieron en estado y categoría; no es inferencia LLM.
- Ollama: 2/3 coincidieron en un subconjunto distinto; «red privada» siguió retenida.
- Son conjuntos pequeños y diferentes: no afirmamos una mejora estadística general.
Fuente: reports/tests_ep3.xml · reports/review_demo.json · reports/review_ollama.json

## 12 · Por qué elegimos estos componentes
- Reglas SLA en código: una misma entrada produce la misma prioridad y plazo de respuesta.
- Ollama redacta con contexto recuperado; las citas y afirmaciones pasan por controles.
- JSONL conserva el árbol de pasos; el dashboard web se ejecuta con la app existente.
- La revisión humana decide si el borrador puede utilizarse; CAT-IA no actúa sobre cuentas.
Fuente: catia/agent.py · docs/ep3_registros.md · docs/03_agentes_ea2.md

## 13 · Mejoras propuestas para la ET
- Selección y carga controlada de documentos: meta de precisión de contexto ≥80% en 20 casos.
- Revisión de afirmaciones: meta de fidelidad ≥90% en 20 respuestas nuevas.
- Reducir llamadas redundantes: medir p95 en ≥30 turnos y buscar una reducción del 20%.
- Son metas de experimentos futuros, no funciones ni resultados logrados en EP3.
Fuente: docs/recomendaciones.md

## 14 · Recorrido final para mostrar en clase
- 1. Consultar «Necesito cotizar soporte técnico para mi VPN» y revisar INT-COM.
- 2. Probar la inyección del guion y comprobar security_blocked sin generación.
- 3. Cargar el JSONL del docente en EP3 y explicar un error desde su span.
- Conclusión: podemos justificar el recorrido del agente y retener borradores inseguros.
Fuente: docs/ep3_pruebas_en_clase.md · docs/ep3_guion.md
