# Guion individual EP3

Cada integrante presenta todo el proyecto. Abrir /ep3, docs/presentacion_EP3_CAT-IA.pdf, docs/ep3_hallazgos.md y el JSONL incluido. El docente puede entregar otro archivo con el mismo formato; no memorizar sus identificadores.

## Apertura · 40 segundos

«CAT-IA prepara borradores de soporte para la organización ficticia Nexo TI. En esta etapa instrumentamos el agente para observar tiempos, tokens, resultados y errores. Podemos seguir una solicitud desde el turno hasta la llamada que falló. La revisión humana sigue siendo obligatoria».

## Arquitectura · 45 segundos

«Cada ejecución tiene un trace_id. Cada paso tiene un span_id y una referencia a su padre. Guardamos los spans al terminar, incluso si hay excepción. Por eso el archivo puede mostrar un hijo antes que su padre. El dashboard reconstruye el árbol mediante identificadores».

## Métricas · 60 segundos

«Medimos seis turnos en tres escenarios. Distinguimos exactitud, consistencia, errores, latencia y recursos. Una respuesta incorrecta puede repetirse de manera consistente. La calidad se revisó con asistencia de Codex y criterios explícitos; no la presentamos como una revisión humana independiente. Los tokens desconocidos quedan null».

## Demostración · 2 minutos

1. Abrir EP3 y cargar reports/ep3_traces.jsonl mediante el selector, como se hará con el archivo del docente.
2. Elegir typical y la traza con error. Localizar llm.generate, su ReadTimeout y el padre tool_draft_response. Explicar que la propagación no representa dos incidentes.
3. Elegir tool_failure. Mostrar ConnectError en la búsqueda y recordar que fue inyectado de forma controlada.
4. Elegir ambiguous. Mostrar que no hay necesariamente una excepción, pero las respuestas pueden ser irrelevantes. Calidad y éxito técnico son dimensiones diferentes.
5. Leer la latencia y los tokens conocidos del turno. No sumar tiempos de hijos a la raíz. No afirmar que un timeout prueba falta de memoria.

## Propuesta ET · 40 segundos

«Proponemos un asistente más conversacional que delimite el caso y permita seleccionar documentos. La carga de archivos tendrá validación, procedencia, permisos y borrado. Evaluaremos si mejora la precisión de contexto y la relevancia sin empeorar fidelidad o p95. No lo implementamos en EP3: ahora presentamos la evidencia y el experimento propuesto».

## Preguntas posibles

¿Por qué SLA es determinista? La política requiere resultados reproducibles según impacto; el modelo no debe cambiar el plazo. La redacción sí admite lenguaje variable y exige revisión.

¿Qué es p95? Un percentil de la distribución observada: aproximadamente 95% de los tiempos quedan por debajo, según el método de interpolación. Con seis casos es una estimación pequeña, no un SLA.

¿Cuál es la diferencia entre log y traza? Cada línea registra un span; trace_id y parent_span_id permiten unir esos registros en el recorrido de una solicitud.

¿Cómo sé qué falló? Leo el span fallido más profundo, el tipo y mensaje, luego reviso el efecto sobre sus padres. La causa probable requiere evidencia adicional si el error no la especifica.

¿Un resultado vacío es un error de red? No. count=0 con ok=true indica consulta completada sin evidencia. ConnectError y ReadTimeout son excepciones y se registran con ok=false.

¿El dashboard calcula la calidad solo con logs? Solo agrega etiquetas de calidad si vienen anotadas con criterio. Los registros sin ellas muestran Sin evaluación. No deriva fidelidad a partir de ok o de la existencia de citas.

¿Qué recursos midieron? Tokens informados por el proveedor y CPU del proceso Python. No medimos CPU ni memoria del servidor Ollama; no atribuimos esos valores a él.

¿Qué falta para producción? Autenticación, permisos, retención de copias y trazas, control distribuido, revisión normativa y evaluación independiente. El historial SQLite sí tiene vencimiento automático; el prototipo local y sus pruebas no certifican cumplimiento legal.

## Actualización de privacidad · 30 segundos

«Filtramos RUT con y sin separadores antes de consultar el modelo. SQLite vuelve a filtrar los mensajes y las respuestas, aunque otra función no haya aplicado el filtro. El hilo vence por defecto a las 24 horas desde su creación y se eliminan también sus borradores. La limpieza corre cada minuto con la app encendida y al arrancar. El filtro no reconoce todos los nombres o direcciones: no afirmamos anonimización completa».

Demostración: escribir «Mi factura tiene un cobro duplicado; RUT 123456789; correo persona@example.com» y abrir la memoria para mostrar `[RUT]` y `[EMAIL]`. La guía completa y las limitaciones están en docs/privacidad.md. El TTL de conversaciones ya está implementado; la retención de copias/exportaciones y trazas es un problema distinto.
