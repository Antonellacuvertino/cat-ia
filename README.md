# CAT-IA · Asistente de tickets con evidencia

Proyecto académico de **Antonella Cuvertino y Miriam Hammami** para ISY0101, Ingeniería de Soluciones con IA. Docente: **Sebastián Ignacio Sánchez Morales**. Nexo TI es una organización **ficticia** usada para el caso de estudio.

CAT-IA clasifica tickets, recupera procedimientos internos simulados y dos síntesis de guías públicas de Mozilla, calcula la prioridad con reglas y propone una **respuesta útil para quien abrió el ticket**, con citas para revisión humana. Funciona localmente con Ollama o con un simulador identificado como tal. No ejecuta acciones sobre cuentas ni envía respuestas a clientes.

## Qué revisar primero

| Etapa | Documento principal | Demostración y evidencia |
|---|---|---|
| Evolución EA1 → EP3 | [Bitácora escrita desde la perspectiva de Antonella](docs/bitacora_evolucion_EA1_EP3.md) y [PDF](deliverables/bitacora_evolucion_EA1_EP3.pdf) | Hitos respaldados por commits y resultados, sin inventar fechas de clases. |
| EA1 · LLM y RAG | [Informe técnico](docs/02_informe_tecnico.md), [dossier](deliverables/dossier_completo_CAT-IA.pdf) y [presentación](deliverables/presentacion_CAT-IA.pdf) | [Resultados EA1](reports/RESUMEN_RESULTADOS.md) y [fuentes](data/sources.json). |
| EP2 · agentes y memoria | [Arquitectura y decisiones](docs/03_agentes_ea2.md) y [presentación](docs/presentacion_EA2_CAT-IA.pdf) | [Resultados EP2](reports/EA2_RESULTADOS.md) y [retroalimentación](reports/FEEDBACK_RESULTADOS.md). |
| EP3 · observabilidad y seguridad | [Presentación actual](docs/presentacion_EP3_CAT-IA.pdf), [revisión docente](docs/revision_docente_EP3.md) y [contrato JSONL](docs/ep3_registros.md) | [Hallazgos](docs/ep3_hallazgos.md), [pruebas](reports/tests_ep3.xml), [guion](docs/ep3_guion.md) y [recorrido](docs/ep3_pruebas_en_clase.md). |

El [índice de documentos](docs/indice.md) distingue los archivos vigentes de las versiones históricas. Los informes antiguos describen el estado de cada evaluación en su momento; el código de `main` corresponde al estado de EP3.

## Ejecutar

En Windows, con Python 3.12:

```powershell
.\instalar.bat
.\instalar_ea2.bat
.\iniciar.bat
```

Abre **http://127.0.0.1:8000** para el agente, **http://127.0.0.1:8000/ep3** para el dashboard y `/docs` para la API. La configuración de ejemplo es [.env.example](.env.example). El modo `demo` redacta orientaciones con **plantillas condicionadas por la evidencia recuperada** para practicar sin Ollama; **no es una inferencia LLM** ni mide la calidad de un modelo. Por ejemplo, ante «Necesito cotizar soporte técnico para mi VPN», pide cantidad de usuarios y necesidades para derivar la cotización, en vez de copiar la definición de Dudas Comerciales. Para Ollama local, instala `qwen2.5:1.5b`, configura `CATIA_PROVIDER=ollama` y la URL de tu servidor en `.env`, y reinicia la app. La recuperación híbrida opcional requiere además `nomic-embed-text` y `CATIA_RETRIEVER=hybrid`; las mediciones entregadas identifican el recuperador utilizado.

Para mostrar EP3: carga `reports/review_ollama_traces.jsonl` con el selector del dashboard, filtra un escenario, selecciona `trace_id` y lee el span fallido más profundo. **Abrir evidencia incluida** muestra el baseline anterior, `reports/ep3_traces.jsonl`. Los dos conjuntos corresponden a momentos distintos y no deben mezclarse como una mejora estadística. El dashboard también admite el formato del [archivo JSONL del docente](docs/ep3_lectura_archivo_docente.md), aunque ese archivo no traiga etiquetas de calidad. [Consultas copiables](docs/ep3_pruebas_en_clase.md).

## Verificar y entregar

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests --junitxml=reports/tests_ep3.xml
.\.venv\Scripts\python.exe -m scripts.evaluate_teacher_review --provider demo
.\.venv\Scripts\python.exe -m scripts.build_ep3_documents
.\.venv\Scripts\python.exe -m scripts.package
.\.venv\Scripts\python.exe -m scripts.check_package
```

Para comprobar el importador del dashboard con ambos formatos JSONL y el borrado de métricas anteriores, ejecuta `node tests/check_ep3_dashboard_import.js` si tienes Node instalado. Esta prueba es adicional a la suite Python.

La última suite registrada tiene **90 pruebas aprobadas**. En seis casos nuevos el simulador coincidió con el estado y categoría esperados; en un subconjunto posterior de tres casos con Ollama coincidieron dos. Una consulta sobre «red privada» siguió retenida por el control temático. Las pruebas funcionales no certifican fidelidad semántica. La evaluación de tres borradores del baseline fue asistida por Codex y está pendiente de validación independiente por las estudiantes. [Interpretación y límites](docs/revision_docente_EP3.md).

El ZIP entregable se genera en `dist/CAT-IA_entrega.zip`. `.env`, modelos, memoria SQLite, trazas locales, cachés y ZIP generados quedan fuera de Git. El paquete incluye código, dependencias, corpus, pruebas, documentación, evidencias y presentaciones, y se verifica por hashes y arranque desde una extracción aislada usando las dependencias instaladas.

## Dónde está cada componente

| Ruta | Función |
|---|---|
| `catia/` | FastAPI, recuperación, agentes, memoria, políticas, privacidad y telemetría. |
| `web/` | Interfaz del agente y dashboard EP3. |
| `data/`, `config/` | Fuentes internas simuladas, síntesis externas y parámetros RAG. |
| `prompts/v1.txt`–`v5.txt` | Versiones de las instrucciones del **agente CAT-IA**; `v5` es la activa en el agente conversacional. Son código del proyecto, no instrucciones para quien revisa el repositorio. |
| `tests/`, `evaluation/`, `reports/` | Pruebas, conjunto sintético y resultados identificados por etapa y proveedor. |
| `docs/`, `deliverables/` | Fuentes editables y PDF para evaluación y defensa. |

La memoria SQLite conserva tres turnos y caduca por defecto a las 24 horas; se filtran patrones de datos personales antes del modelo y de nuevo al guardar. [Alcance real del filtro](docs/privacidad.md). Las citas prueban procedencia textual, no respaldo completo; toda salida exige revisión humana. No hay autenticación empresarial, cifrado de la base ni evaluación generalizable de calidad. El chat con selección y carga de documentos se documenta como [propuesta para ET](docs/recomendaciones.md).
