"""Genera hallazgos y diapositivas EP3 desde evidencia, sin fabricar una evaluación nueva."""
import json
import statistics
from scripts.build_documents import ROOT, FONT, BOLD, GREEN, PAPER, LIME, markdown_pdf
from scripts.build_ea2_documents import paragraph
from reportlab.pdfgen import canvas


def main():
    data=json.loads((ROOT/'reports/ep3_ollama_evaluation.json').read_text('utf-8'))
    spans=[json.loads(line) for line in (ROOT/'reports/ep3_traces.jsonl').read_text('utf-8').splitlines()]
    # Usar la raíz del span, igual que el dashboard: incluye toda la coordinación.
    lat=sorted(r['latency_ms'] for r in spans if r['parent_span_id'] is None)
    position=(len(lat)-1)*.95;lo=int(position)
    median_ms=statistics.median(lat)
    p95_ms=lat[lo]+(lat[min(lo+1,len(lat)-1)]-lat[lo])*(position-lo)
    errors=[r for r in spans if not r['ok']]
    rate=len({r['trace_id'] for r in errors})/data['n']
    quality={k:[r['quality'][k] for r in data['rows'] if r['quality'][k] is not None]
             for k in ['faithfulness','context_precision','answer_relevancy']}
    text=['# EP3 · Hallazgos verificables',
          'Documentación: 01/12/2026. Evidencia de inferencia del 26/11/2026. Seis turnos sintéticos, tres escenarios, dos repeticiones. TF-IDF y qwen2.5:1.5b; sin cambiar el modelo entre casos.',
          '## Métricas agregadas',
          f"Mediana: {median_ms:.2f} ms; p95: {p95_ms:.2f} ms. Exactitud de categoría: {data['category_accuracy']:.1%}; consistencia de estado: {data['status_consistency']:.1%}; trazas con excepción: {rate:.1%}.",
          'Las latencias proceden de las raíces instrumentadas, igual que el dashboard. El informe de ejecución también conserva el temporizador interno del agente, que excluye coordinación adicional.',
          ' · '.join(f'{k}: {sum(v)/len(v):.1%} (n={len(v)})' for k,v in quality.items()),
          'Tríada revisada con asistencia de Codex, no validada independientemente por las estudiantes. Los fallos no se califican con cero ni uno por defecto: se excluyen con null. No extrapolar al tráfico real.',
          '## Localización de fallas']
    for r in errors:
        text.append(f"- trace_id={r['trace_id']}; span_id={r['span_id']}; {r['name']}; {r['error_type']}; {r['latency_ms']:.2f} ms.")
    text += ['## Interpretación',
             'El ReadTimeout de llm.generate es más profundo que el error propagado en tool_draft_response. No son dos incidentes independientes. Los ConnectError de búsqueda son fallos inyectados identificados en el evaluador. Tres trazas con excepción no equivalen a tres caídas reales del servicio.',
             'Las dos preguntas ambiguas produjeron respuestas repetidas sobre Firefox sin que el usuario lo mencionara: consistencia no implica relevancia. La respuesta típica pide el número de factura pero adelanta una corrección sin la condición de revisión de INT-FAC.',
             '## Propuestas vinculadas',
             'Solicitar aclaración ante preguntas sin referente: mejorar relevancia frente al 0 observado en las dos respuestas ambiguas. Cachear embeddings y medir por etapa: reducir p95 sin ocultar timeouts. Chat con selección documental y carga controlada en ET: mejorar precisión de contexto frente a 0 en las consultas ambiguas y controlar contaminación entre casos. Las metas son hipótesis, no resultados logrados.',
             '## Validación', 'Pruebas de software: reports/tests_ep3.xml. Navegador: reports/browser_ep3.json. La captura docs/ep3_dashboard.png procede de cargar el JSONL real mediante el selector. CPU es del proceso Python, no del servidor Ollama.']
    source='\n\n'.join(text)+'\n'
    (ROOT/'docs/ep3_hallazgos.md').write_text(source,encoding='utf-8')
    slides=[('CAT-IA · EP3', ['Ingeniería de Soluciones con IA · ISY0101','Antonella Cuvertino y Miriam Hammami','Docente: Sebastián Ignacio Sánchez Morales','Observabilidad · Presentación individual']),
      ('Qué observamos', ['El agente consulta, redacta y registra borradores.','EP3 permite saber qué paso falló y cuánto consumió.','ET queda como propuesta: aún no añadimos carga de archivos al RAG.']),
      ('Árbol de ejecución', ['Turno → planificación → herramientas → generación.','trace_id agrupa el turno; span_id identifica el paso.','parent_span_id conecta el padre; los errores se conservan en los hijos.']),
      ('Métricas y alcance', [f"6 turnos: mediana {median_ms/1000:.1f} s; p95 {p95_ms/1000:.1f} s.",f"Exactitud {data['category_accuracy']:.0%}; consistencia de estado {data['status_consistency']:.0%}.",'Tokens conocidos y CPU Python; no afirmar memoria o CPU de Ollama.']),
      ('Calidad no es solo citar', ['Tríada con revisión asistida y evidencia por afirmación.','Dos respuestas ambiguas fueron consistentes, pero irrelevantes.','Una cita auténtica no respalda automáticamente toda la respuesta.']),
      ('Interpretación en vivo', ['Cargar JSONL → filtrar escenario → seleccionar trace_id.','Buscar el span fallido más profundo y leer tipo y mensaje.','count=0 / ok=true es distinto de ConnectError o ReadTimeout.']),
      ('Seguridad implementada', ['Entrada máxima de 4000 caracteres y herramientas permitidas.','Filtro de datos antes del modelo y al guardar mensajes y respuestas.','Historial: 24 h por defecto; limpieza al arrancar y cada minuto activo.','Logs filtrados; revisión humana y JSONL procesado localmente.']),
      ('Propuesta para ET', ['Chat de asistente con selección de documentos por caso.','Carga validada con origen, hash, permisos y borrado.','Medir precisión de contexto, relevancia, fidelidad y p95 antes/después.'])]
    c=canvas.Canvas(str(ROOT/'docs/presentacion_EP3_CAT-IA.pdf'),pagesize=(960,540))
    c.setTitle('CAT-IA · Observabilidad EP3');c.setAuthor('Antonella Cuvertino y Miriam Hammami')
    for i,(title,lines) in enumerate(slides):
        c.setFillColor(PAPER);c.rect(0,0,960,540,fill=1,stroke=0)
        paragraph(c,title,45,480,860,34)
        if i == 2:
            # Árbol ilustrativo: llm.generate es hijo de la herramienta de borrador;
            # el planificador puede repetirse y SLA no es obligatorio en cada turno.
            c.setStrokeColor(GREEN);c.setLineWidth(1.4)
            c.line(480,345,480,305);c.line(135,305,795,305)
            for x in [135,355,575,795]:c.line(x,305,x,280)
            c.line(795,235,795,190)
            boxes=[(395,345,170,'turn'),(50,235,170,'llm.plan'),
                   (270,235,170,'tool_search_*'),(490,235,170,'tool_check_sla_*'),
                   (710,235,170,'tool_draft_response'),(710,145,170,'llm.generate')]
            for x,y,w,label in boxes:
                c.setFillColor(LIME);c.roundRect(x,y,w,45,7,fill=1,stroke=1)
                c.setFillColor(GREEN);c.setFont(FONT,13);c.drawCentredString(x+w/2,y+17,label)
            paragraph(c,'Ejemplo de jerarquía; la secuencia depende del plan. SLA es opcional.',50,100,850,16)
            paragraph(c,'trace_id une la solicitud · parent_span_id conecta cada paso con su padre.',50,70,850,16)
        else:
            y=365
            for line in lines:y-=paragraph(c,line,50,y,850,22)+25
        c.setFont(FONT,10);c.setFillColor(GREEN);c.drawString(45,25,f'EP3 · Evidencia y límites · {i+1}/{len(slides)}');c.showPage()
    c.save()
    markdown_pdf((ROOT/'docs/ep3_guion.md').read_text('utf-8'),ROOT/'deliverables/guion_EP3.pdf')
    print('Presentación, hallazgos y guion EP3 generados.')


if __name__=='__main__':main()
