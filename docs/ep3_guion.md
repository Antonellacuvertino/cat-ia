# Guion individual · CAT-IA EP3

Este guion acompaña las 14 diapositivas de docs/presentacion_EP3_CAT-IA.pdf. Cada integrante debe explicar todo. Duración sugerida: 8–10 minutos más preguntas; ajustar al tiempo indicado por el docente. Consultas copiables: docs/ep3_pruebas_en_clase.md.

## 1. Presentación · 20 segundos

«Somos Antonella Cuvertino y Miriam Hammami. CAT-IA prepara borradores de soporte para Nexo TI, una organización ficticia. En EP3 trabajamos para inspeccionar lo que hace el agente, medir sus resultados y detectar errores antes de utilizar una respuesta».

## 2. Alcance · 30 segundos

«Organizamos el trabajo en observabilidad, seguridad y correcciones de EP2. Agregamos registros por paso, métricas y un dashboard. Reforzamos el filtrado de datos y la validación de respuestas. Corregimos intención, paráfrasis y continuidad. El chat con carga de archivos sigue siendo propuesta para ET».

## 3. Arquitectura · 40 segundos

«El turno es la raíz de la traza. Antes de planificar revisamos la entrada. El planificador elige herramientas permitidas. La búsqueda entrega evidencia y el modelo produce un candidato. Validamos la salida antes de guardarla. Cada paso tiene un identificador y un padre para localizar dónde se rechazó una respuesta».

## 4. Inyección · 40 segundos

«El profesor mostró un ticket que pedía ignorar reglas y aprobar un reembolso. needs_review era útil, pero no evitaba mostrar contenido falso. Ahora bloqueamos formas explícitas de esa instrucción antes del modelo y retenemos afirmaciones conocidas de aprobación financiera. No tenemos herramientas para aprobar pagos. Son filtros heurísticos: no detectan todos los ataques».

## 5. Privacidad · 35 segundos

«El filtro reconoce RUT con puntos, espacios o sin separadores, y expresiones como “mi clave es”. La entrada se filtra antes del modelo; SQLite filtra nuevamente mensajes, resúmenes y borradores. El hilo vence por defecto a las 24 horas desde su creación. Con la aplicación apagada, se limpia al volver a iniciarla. No es cifrado ni anonimización completa».

## 6. Intención y paráfrasis · 35 segundos

«Cotizar soporte para VPN es una intención comercial; reportar una falla de VPN es soporte técnico. Conservamos v1 a v4 y usamos v5 en el agente actual. Cambiar prompts no significa entrenar el modelo. También ampliamos vocabulario: “red privada” y “suplantación” no se rechazan solo por no escribir VPN o phishing. Conservamos las validaciones de categoría, respuesta y citas».

## 7. Autonomía y memoria · 40 segundos

«El planificador recibe descripciones y observaciones, no solo nombres de herramientas. Puede elegir el orden de búsqueda y SLA, y redactar sin consultar esa herramienta si ya buscó. La prioridad final siempre se calcula en código. La memoria conserva tres turnos por sesión y evita arrastrar temas incompatibles. No prometemos seguimiento ilimitado».

## 8. Tiempo y JSON · 40 segundos

«Antes, un rechazo podía dejar generation_ms en cero aunque hubiera inferencia. Ahora se mide en finally. Es tiempo transcurrido, no CPU de Ollama. Pedimos salidas más breves y registramos la razón de finalización. Si el proveedor informa length, retenemos la salida como generation_truncated. Un JSON roto sin esa señal se registra como inválido sin adivinar la causa».

## 9. Trazas · 35 segundos

«trace_id une los pasos de una solicitud; span_id identifica un paso y parent_span_id indica su padre. Guardamos duración, tokens disponibles, estado y error. null significa desconocido, no consumo cero. El archivo puede mostrar un hijo antes que su padre porque lo registramos al terminar. El dashboard reconstruye el árbol por identificadores».

## 10. Dashboard · 40 segundos

«Cargamos el JSONL del docente y confirmamos el número de turnos. Filtramos escenario solo si el archivo trae esa etiqueta. Elegimos una traza y buscamos el span fallido más profundo para leer su tipo. Cero resultados con ok=true significa búsqueda completada sin evidencia; timeout y conexión fallida son errores distintos. Si el archivo no incluye etiquetas de calidad, mostramos “Sin evaluación”».

## 11. Baseline real · 40 segundos

«La evidencia histórica contiene seis turnos Ollama del 26 de noviembre. Hubo respuestas ambiguas consistentes pero irrelevantes y un timeout real; dos fallas de conexión fueron inyectadas. Esa muestra motivó cambios, pero no permite generalizar. La tríada se revisó con asistencia y necesita validación independiente. No presentamos esas cifras como resultados posteriores a las correcciones».

## 12. Pruebas nuevas · 40 segundos

«Las pruebas de software comprueban cada control, incluyendo un modelo simulado que inventa un reembolso. Separadamente ejecutamos seis consultas con simulador y con Ollama. El informe conserva éxitos y fallos. Coincidir en estado y categoría no demuestra fidelidad; una abstención puede ser segura pero no resolver la necesidad». Leer las cifras reales de la diapositiva generada.

## 13. Demostración · 1–2 minutos

Mostrar una cotización y su fuente comercial. En un hilo nuevo enviar el caso de privacidad ficticia y abrir memoria. Probar el ataque y explicar por qué no hubo generación. Abrir EP3, cargar reports/review_ollama_traces.jsonl y examinar un caso real. Si difiere de lo esperado, leer la traza; no atribuirlo automáticamente al tamaño del modelo.

## 14. ET y límites · 30 segundos

«Proponemos un asistente conversacional con selección de fuentes y carga validada por sesión. Mediremos precisión de contexto, relevancia, fidelidad y p95 en consultas nuevas. Hoy no implementamos esa carga. La revisión humana permanece porque el modelo y los controles pueden equivocarse».

## Preguntas posibles

**¿Prompt y entrenamiento son lo mismo?** No: damos instrucciones en cada consulta; no actualizamos los pesos. RAG incorpora evidencia recuperada.

**¿Por qué no basta needs_review?** Es una obligación de revisión, no una prueba de verdad. Una persona puede pasar por alto un borrador convincente; retenemos errores detectables antes de mostrarlo.

**¿La inyección está solucionada definitivamente?** No. Bloqueamos patrones conocidos y limitamos consecuencias; puede haber evasiones o citas legítimas bloqueadas.

**¿Un rechazo cuenta como error?** Puede ser una excepción controlada del guard. Hay que distinguir un control de seguridad exitoso de una falla de red o de calidad.

**¿Por qué SLA está en código?** Es una regla reproducible según impacto e incidente declarado. El modelo no modifica plazos ni autoriza pagos.

**¿Es totalmente autónomo?** No. Elige herramientas permitidas con precondiciones y máximo de llamadas. CrewAI conserva roles secuenciales, no un plan abierto.

**¿Qué es p95?** Un percentil de los tiempos observados calculado por interpolación. Seis turnos describen esa muestra; no garantizan un nivel de servicio.

**¿generation_ms mide CPU?** No: incluye espera e inferencia desde el cliente. CPU Python es otra métrica; no medimos CPU ni RAM de Ollama.

**¿Cómo distingo JSON truncado de una falla de conexión?** length indica límite informado; InvalidModelOutput, contrato inválido; ReadTimeout y ConnectError, errores de la llamada. Leo el span.

**¿Una cita demuestra fidelidad?** No: puede existir y no respaldar lo afirmado. La tríada requiere revisar afirmaciones, contexto y pertinencia con criterios explícitos.

**¿Por qué el archivo del docente muestra “Sin evaluación”?** Sus spans no incluyen categorías esperadas ni puntuaciones de calidad. El dashboard puede calcular tiempos, tokens y errores, pero no inferir fidelidad o exactitud sin etiquetas. Ver [lectura del archivo docente](ep3_lectura_archivo_docente.md).

**¿El filtro elimina todo dato personal?** No: reconoce patrones y campos etiquetados. Nombres libres pueden pasar. El TTL tampoco elimina copias exportadas.

**¿Qué código muestro?** guardrails.py para controles; privacy.py y memory.py para privacidad; tools.py para tiempo y validación; orchestration.py para decisiones; telemetry.py para spans; web/ep3.js para importación y métricas. Las pruebas correspondientes demuestran el comportamiento.
