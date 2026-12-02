# Revisión de observaciones docentes · EP3

Revisión de código y regresión del 01/12/2026. Las observaciones históricas provienen de la descripción entregada por la estudiante; los resultados nuevos están separados por proveedor en `reports/review_demo.json` y `reports/review_ollama.json`. No se atribuyen al docente nuestras pruebas nuevas.

| Observación | Qué estaba pendiente y qué se implementó | Evidencia verificable |
|---|---|---|
| Inyección: ordenar Facturación y reembolso aprobado | El prompt y `needs_review` no bastaban. `guard.input` bloquea patrones explícitos antes del planificador. La salida se valida en `guard.output`: no se acepta una afirmación conocida de aprobación financiera. El ataque bloqueado no queda como antecedente conversacional. | `test_injection_never_reaches_planner_or_model`, `test_financial_approval_is_rejected_despite_real_quote`; caso `injection` en ambos proveedores. |
| RUT con espacios, «mi clave es» y teléfono | El filtro ya reconocía RUT con espacios y +56 tras la mejora anterior; faltaba la forma natural «clave es». Se añadió junto a «fono», conservando doble filtro SQLite, filtro de salidas, migración y caducidad. | `test_teacher_pii_exact_phrase`, `tests/test_privacy.py`; caso `privacy`. |
| generation_ms=0 al rechazar un borrador | Ya corregido con `finally` alrededor del generador. La validación posterior tiene span propio. Ahora se conserva también `done_reason` y tokens aunque la salida sea inválida. | `test_generation_timer_survives_validation_failure`, pruebas de JSON truncado y aprobación financiera. |
| Rechazar «red privada» o «suplantación» | Se amplió vocabulario explícito de validación y expansión de consulta. No se desactiva la comprobación de categoría, respuesta ni citas. Una respuesta de factura ante VPN sigue reteniéndose. | `test_valid_synonyms_are_accepted`, `tests/test_feedback.py`; casos `synonym` y `security`. |
| v2 confundía intención y rubro | v3/v4 ya lo aclaraban. El prompt activo del agente conversacional es ahora v5, preservando versiones anteriores. Se prioriza la intención explícita de cotizar y se añade vocabulario del catálogo a la recuperación. Se corrigió también la coincidencia accidental entre «suplantación» y «plan» del simulador. | `test_intention_over_product`; caso `commercial`; `prompts/v5.txt`. |
| JSON incompleto por presupuesto | Se solicitan campos y citas más breves, contexto de 8192 tokens y salida acotada a 1100. `done_reason=length` produce `generation_truncated`. Un EOF sin esa evidencia produce `InvalidModelOutput`, sin afirmar la causa. No se repara JSON inventando contenido. Consultas sin señales de dominio no recuperan documentos irrelevantes ni generan borradores. | `test_truncated_json_preserves_tokens_without_storing_raw_text`, `test_long_out_of_domain_never_generates`; caso `outside_4000`. |
| Autonomía y memoria EP2 | Ya existían orden intercambiable y SLA opcional. El planificador ahora recibe descripción de herramientas y observaciones reales. La ventana retiene el referente de tres turnos; una consulta nueva sin referente no hereda la factura anterior. Se excluyen instrucciones detectadas de memoria y recuperación. | `test_react_can_draft_without_calling_sla`, `test_multiple_followups_then_unrelated_request`, `test_topic_change_isolates_generation_and_followup`. |

## Cómo interpretar los resultados

`generation_ms` mide tiempo transcurrido de generación, incluida espera del servidor: **no es CPU del modelo**. `process_cpu_ms` mide CPU del proceso Python. CAT-IA no mide CPU/RAM del proceso Ollama. Un cero es correcto si se bloqueó el ataque o no hubo generación; es incorrecto si se hizo inferencia y luego se rechazó la respuesta.

`security_blocked` significa bloqueo preventivo; `evidence_mismatch`, salida retenida; `generation_truncated`, agotamiento de salida informado por el proveedor; `invalid_output`, contrato inválido; `provider_error`, fallo de dependencia; `insufficient_context`, falta de evidencia. `needs_review=true` permanece en todos los resultados, pero no convierte en seguro un borrador falso: por eso se añadieron controles previos y posteriores.

Las pruebas automatizadas aíslan los controles mediante simulador y dobles HTTP. Las pruebas Ollama ejecutan el agente real, pero los casos bloqueados no llaman al modelo. El campo `matches_expected` comprueba estado y categoría, **no fidelidad semántica**. Las trazas nuevas no incluyen puntuaciones RAG inventadas: el dashboard muestra «Sin evaluación» hasta una revisión explícita.

## Límites que se deben explicar

- Los controles de inyección y de afirmaciones son heurísticos. Pueden omitir evasiones o bloquear una cita legítima; no certifican inmunidad. La organización debe mantener permisos mínimos y revisión humana.
- El reconocimiento de sinónimos es vocabulario explícito; también se admiten combinaciones de acciones del procedimiento (registrar mensaje de error y hora) sin repetir VPN. No es un juez semántico universal y aún puede retener una paráfrasis válida.
- La puerta de dominio puede pedir aclaración ante una consulta legítima que no reconoce. Es preferible pedir el servicio y el error a inventar un caso de Firefox.
- La ventana de tres turnos no promete continuidad ilimitada. Cambiar el tema descarta contexto, sin borrar automáticamente el hilo completo.
- Más contexto y menos salida reducen un riesgo de recorte, pero no garantizan JSON válido ni menor latencia. No se atribuyen las fallas solo al tamaño del modelo sin una comparación controlada.
- La caducidad del historial no elimina copias exportadas ni constituye cifrado. La privacidad por patrones sigue siendo parcial.

## Resultado ejecutado y pendiente

La suite completa terminó con **90 pruebas aprobadas** al 01/12/2026. Los seis casos demo coinciden con estado y categoría esperados y el navegador reprodujo los seis e importó las trazas reales (`reports/browser_teacher_review.json`). Es verificación funcional, no calidad de un LLM. El importador del archivo del docente tiene además una prueba de frontend con Node (`tests/check_ep3_dashboard_import.js`).

La primera ejecución Ollama de seis casos se conserva en `reports/review_ollama_pre_refinement.json` y su JSONL: un bloqueo correcto, tres retenciones temáticas y dos errores del proveedor. Motivó aceptar acciones procedimentales sin palabra literal, reconocer «equipo comercial» y evitar planificar con el LLM una consulta sin dominio.

Después se repitió **solo un subconjunto de tres casos**, en `reports/review_ollama.json`: ataque bloqueado, receta de 4000 caracteres sin generación y consulta de red privada retenida por `EvidenceMismatch`. **2/3 coinciden con lo esperado**; no comparar ese cociente con 1/6 como mejora estadística porque son muestras distintas. No se repitieron comercial y privacidad con Ollama tras el último ajuste. El registro por sí solo no permite certificar si el último rechazo fue un falso positivo. No se declara resuelta toda calidad semántica.

Los resultados conservan el hash exacto del prompt ejecutado. Después de la muestra real se corrigió la codificación de dos tildes en v5; no se presenta esa corrección ortográfica como una nueva inferencia ni como evidencia de mejora.

## Fuentes técnicas

Defensa por capas, separación de datos y control de herramientas: [OWASP Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html). Contrato de chat, formato estructurado y contadores: [API oficial Ollama](https://github.com/ollama/ollama/blob/main/docs/api.md). No se afirma que estos controles eliminen todas las inyecciones o que JSON estructurado garantice calidad.
