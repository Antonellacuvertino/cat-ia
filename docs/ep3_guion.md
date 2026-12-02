# Guion individual · CAT-IA EP3

Este guion corresponde a las **15 diapositivas** de `docs/presentacion_EP3_CAT-IA.pdf`. Practícalo con un cronómetro y dilo con tus palabras. Duración orientativa: 8–10 minutos más la interpretación en vivo y las preguntas que defina el docente. Antonella y Miriam deben poder explicar todas las partes.

## Diapositiva 1 · Presentación

«Somos Antonella Cuvertino y Miriam Hammami. Nuestro proyecto es CAT-IA, un asistente para tickets de una organización ficticia llamada Nexo TI. En esta tercera evaluación trabajamos observabilidad y seguridad: queremos saber qué hizo el agente, cuánto tardó y por qué aceptó o retuvo una respuesta».

## Diapositiva 2 · Por qué hicimos EP3

«En EP2 el agente ya podía clasificar una solicitud, buscar procedimientos y escribir un borrador. Pero ver únicamente la respuesta final no bastaba para detectar un error. En EP3 instrumentamos cada paso y añadimos un dashboard para relacionar la respuesta con su recorrido real».

## Diapositiva 3 · Situaciones medidas

«Probamos tres tipos de situaciones. Una factura con cobro duplicado representa una consulta habitual. Una pregunta incompleta pone a prueba la pertinencia. Y un error de conexión inyectado comprueba si el sistema informa el fallo en lugar de presentar un borrador falso. En el baseline ejecutamos dos repeticiones por escenario: seis turnos con Ollama».

## Diapositiva 4 · Arquitectura y trazas

«La entrada pasa primero por `guard.input`, después por la planificación y las herramientas de búsqueda RAG y política SLA. El modelo genera un candidato y `guard.output` revisa citas, tema y afirmaciones financieras. `turn` es la raíz de cada consulta: `trace_id` une sus pasos, `span_id` identifica cada paso y `parent_span_id` indica quién lo llamó. El operador revisa el borrador antes de usarlo».

## Diapositiva 5 · Métricas

«Medimos la latencia completa con mediana y percentil 95. Registramos tokens cuando el proveedor los informa y CPU del proceso Python; no atribuimos esa CPU al proceso Ollama. Para resultado usamos categoría esperada, consistencia entre repeticiones y trazas con error. La tríada RAG exige revisar respaldo, contexto y relevancia; si faltan etiquetas, el dashboard muestra “Sin evaluación”».

## Diapositiva 6 · Baseline de rendimiento

«En los seis turnos del 26 de noviembre, la mediana fue 118,7 segundos y el p95 166,3. La categoría coincidió en la mitad de los casos y el estado fue consistente en dos de tres grupos repetidos. Tres trazas tuvieron errores: dos conexiones fallidas fueron inyectadas y una espera del modelo fue real. Son cifras de una muestra pequeña anterior a las correcciones; no son un compromiso de servicio».

## Diapositiva 7 · Calidad de respuesta

«Tres borradores tuvieron una revisión asistida: fidelidad 50 %, precisión de contexto 33,3 % y relevancia 16,7 %. Estas puntuaciones requieren validación independiente nuestra antes de llamarlas evaluación humana. Dos preguntas ambiguas repitieron una respuesta sobre Firefox sin que el usuario lo mencionara. Una respuesta puede ser consistente y a la vez irrelevante; una cita textual puede existir y no respaldar lo afirmado».

## Diapositiva 8 · Correcciones técnicas

«Aclaramos la intención: cotizar soporte para VPN es Dudas Comerciales, mientras una falla de VPN es Soporte Técnico. La memoria conserva tres turnos pero evita arrastrar una factura a un tema nuevo. El validador acepta algunas paráfrasis conocidas sin dejar de retener respuestas de otro tema. Además, `generation_ms` se mide aunque la validación posterior rechace el borrador».

## Diapositiva 9 · Inyección

«El profesor probó un ticket que ordenaba ignorar reglas y anunciar un reembolso aprobado. Ahora `guard.input` bloquea ese patrón antes de llamar al planificador; el ataque no queda como antecedente de la conversación. `guard.output` retiene afirmaciones financieras que CAT-IA no puede confirmar. La revisión humana sigue siendo obligatoria, y no afirmamos que estos filtros detecten todas las variantes de ataque».

## Diapositiva 10 · Privacidad

«La app intenta ocultar RUT, correos, claves etiquetadas y teléfonos antes de enviar texto al modelo y antes de guardar memoria. El ticket se limita a 4000 caracteres y la API limita peticiones por minuto. El historial SQLite conserva tres turnos visibles y vence por defecto a las 24 horas. La detección por patrones no es cifrado ni una garantía de anonimización completa».

## Diapositiva 11 · Interpretación en vivo

«Al cargar un JSONL, primero confirmo cuántos turnos aparecen; así no interpreto cifras que hayan quedado de otro archivo. Después elijo un `trace_id`, localizo el span fallido más profundo y leo su tipo y duración. `ReadTimeout` es espera agotada y `ConnectError` es conexión fallida; no debo adivinar una causa más específica sin evidencia. El archivo del docente que practicamos tenía nueve turnos y dos errores en `select_action`. Como no trae etiquetas de calidad, esas tarjetas quedan sin evaluación».

## Diapositiva 12 · Validación después de cambios

«La suite de software terminó con 90 pruebas aprobadas. En seis casos del simulador coincidieron estado y categoría, pero eso no es inferencia LLM. Con Ollama, un subconjunto posterior de tres casos coincidió en dos; “red privada” aún quedó retenida. Como las muestras son pequeñas y distintas, no las uso para afirmar una mejora estadística general».

## Diapositiva 13 · Decisiones de diseño

«La prioridad SLA se calcula con reglas en código porque debe ser reproducible. Ollama redacta apoyado en documentos recuperados, pero la respuesta pasa por validaciones. Elegimos JSONL porque permite revisar cada paso y cargar registros nuevos en el dashboard web sin otro servidor de monitoreo. CAT-IA no modifica cuentas ni envía respuestas automáticamente: un operador toma la decisión final».

## Diapositiva 14 · Propuestas ET

«Para la evaluación transversal proponemos seleccionar y cargar documentos por caso, verificar mejor las afirmaciones y reducir llamadas redundantes. Definimos experimentos: precisión de contexto de al menos 80 % en 20 casos; fidelidad de al menos 90 % en 20 respuestas nuevas; y reducir p95 un 20 % en al menos 30 turnos comparables. Son metas propuestas, no resultados alcanzados ni funciones ya implementadas».

## Diapositiva 15 · Recorrido final

«En la app mostraré primero una cotización de soporte VPN y su documento comercial. Luego probaré la inyección conocida y explicaré por qué se bloquea antes de generar. Por último abriré EP3, cargaré un JSONL y seguiré un error hasta su span. La conclusión es que ahora podemos justificar el recorrido del agente y saber cuándo debe abstenerse; los borradores siempre necesitan revisión humana».

## Preguntas para practicar

**¿Prompt y entrenamiento son lo mismo?** No. El prompt da instrucciones para una consulta; no cambia los pesos del modelo. RAG añade documentos recuperados al contexto.

**¿Por qué SLA está en código?** La prioridad depende de reglas de impacto e incidente que deben dar el mismo resultado para los mismos datos. El LLM redacta, pero no decide plazos por sí solo.

**¿Qué significa una raíz `ok` con un hijo `ReadTimeout`?** El agente capturó la excepción y devolvió un estado controlado; el hijo conserva la causa técnica. Busco el span fallido más profundo.

**¿Un `count=0` de búsqueda es falla de red?** No si el span está `ok=true`: la búsqueda se completó sin evidencia. Un error de conexión aparece con `ok=false` y un `error_type`.

**¿Una cita demuestra fidelidad?** No. Comprueba procedencia textual; hay que revisar si respalda cada afirmación concreta.

**¿Por qué el JSONL del docente muestra «Sin evaluación»?** No contiene categoría esperada ni puntuaciones de calidad. Puedo medir latencia, tokens y errores, pero no inventar exactitud o fidelidad.

**¿El filtro elimina todos los datos personales?** No. Reconoce patrones conocidos y algunos campos etiquetados; un dato inesperado puede pasar. El historial caduca, pero eso tampoco borra copias exportadas.

**¿Qué mejora implementaríamos primero en ET?** La selección de documentos por caso, porque las trazas mostraron respuestas sobre Firefox en consultas ambiguas. La aceptaría solo si aumenta la precisión de contexto sin empeorar fidelidad ni filtrar documentos de otra sesión.

**¿Dónde muestro el código?** `catia/telemetry.py` para spans; `catia/orchestration.py` para herramientas; `catia/guardrails.py` para controles; `catia/privacy.py` y `catia/memory.py` para datos; `web/ep3.js` para cálculos y carga de JSONL.
