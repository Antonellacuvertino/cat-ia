"""Genera hallazgos y diapositivas EP3 desde evidencia, sin fabricar una evaluación nueva."""
import json
import statistics
import xml.etree.ElementTree as ET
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
             'Actualización 01/12: ya se añadió una puerta de dominio que pide aclaración sin generar cuando no reconoce el caso. Se valida aparte en reports/review_*.json; las cifras anteriores siguen siendo el baseline histórico. Chat con selección documental, carga controlada y optimizaciones de recuperación quedan para ET. Las metas son hipótesis, no resultados logrados.',
             '## Validación', 'Pruebas de software: reports/tests_ep3.xml. Navegador: reports/browser_ep3.json. La captura docs/ep3_dashboard.png procede de cargar el JSONL real mediante el selector. CPU es del proceso Python, no del servidor Ollama.']
    source='\n\n'.join(text)+'\n'
    (ROOT/'docs/ep3_hallazgos.md').write_text(source,encoding='utf-8')
    suite=ET.parse(ROOT/'reports/tests_ep3.xml').getroot().find('testsuite')
    tests=f"{suite.attrib['tests']} pruebas; {suite.attrib['failures']} fallos; {suite.attrib['errors']} errores."
    runs=[]
    for provider in ['demo','ollama']:
        path=ROOT/f'reports/review_{provider}.json'
        if path.exists():
            run=json.loads(path.read_text('utf-8'))
            runs.append(f"{provider}: {run['matches_expected']}/{run['n']} casos coinciden con estado y categoría esperados.")
    slides=[
      ('CAT-IA · Evaluación 3', ['De una respuesta de soporte a una ejecución que podemos inspeccionar.','Antonella Cuvertino y Miriam Hammami · ISY0101','Docente: Sebastián Ignacio Sánchez Morales · 01/12/2026']),
      ('Qué se trabajó en EP3', ['Observabilidad: tiempos, tokens, errores y recorrido del agente.','Seguridad: filtrar datos, retener respuestas inválidas y mantener revisión humana.','Correcciones EP2: intención, continuidad y decisiones de herramientas.']),
      ('Arquitectura y controles', []),
      ('Inyección y decisiones financieras', ['Antes: el ticket podía ordenar otra categoría y un reembolso aprobado.','Ahora: guard.input bloquea patrones conocidos antes del modelo; no conserva el ataque como antecedente.','guard.output retiene afirmaciones conocidas de aprobación financiera. Revisión humana sigue obligatoria.']),
      ('Privacidad antes de guardar', ['«Mi rut 12.345.678 - 9, mi clave es Hola123» → etiquetas RUT y SECRETO.','La consulta se filtra antes del modelo; mensajes y borradores se filtran nuevamente en SQLite.','El historial vence a las 24 h por defecto. Limpieza al iniciar, al acceder y cada minuto activo.']),
      ('Intención y paráfrasis', ['Cotizar soporte para VPN → Dudas Comerciales; una suplantación → Soporte Técnico.','«Red privada» se reconoce como variante de VPN en búsqueda y validación.','Prompt activo v5: instrucciones, campos breves y evidencia. Las versiones anteriores se conservan; no entrenamos el modelo.']),
      ('Autonomía y continuidad', ['El planificador ve herramientas, descripciones y observaciones; puede buscar o consultar SLA y omitir esa consulta.','La política final de prioridad sigue en código; redactar exige búsqueda y controles.','Tres turnos por sesión mantienen el referente. Un cambio de tema evita usar antecedentes incompatibles.']),
      ('Tiempos y JSON incompleto', ['generation_ms se mide en finally, incluso si la salida se rechaza después. Es tiempo transcurrido, no CPU de Ollama.','Salida breve: hasta 1100 tokens; done_reason=length se registra como generation_truncated.','Un JSON inválido sin esa señal se retiene sin atribuir una causa no probada. Sin evidencia no hay generación.']),
      ('Qué guarda una traza', ['trace_id identifica el turno; span_id el paso; parent_span_id reconstruye el árbol.','Cada span incluye duración, tokens conocidos, ok y tipo de error; datos desconocidos quedan null.','Un hijo puede fallar y la raíz devolver una abstención controlada: revisar ambos niveles.']),
      ('Dashboard e interpretación en vivo', ['Cargar el JSONL y confirmar turnos y formato; filtrar escenario solo si viene etiquetado.','Elegir trace_id y leer el span fallido más profundo: guard, herramienta o modelo.','Sin etiquetas de calidad, el dashboard muestra Sin evaluación; no inventamos una puntuación.']),
      ('Baseline real: qué aprendimos', [f"26/11 · 6 turnos: mediana {median_ms/1000:.1f} s; p95 {p95_ms/1000:.1f} s.",f"Exactitud {data['category_accuracy']:.0%}; consistencia {data['status_consistency']:.0%}. Dos respuestas consistentes fueron irrelevantes.",'Tríada con revisión asistida de 3 borradores; pendiente validación independiente. Estas cifras preceden a las correcciones nuevas.']),
      ('Regresión de las correcciones', [tests]+runs+['Ollama: subconjunto nuevo, no comparación estadística. La consulta de red privada sigue retenida; no certificamos calidad semántica.']),
      ('Recorrido para mostrar la app', ['1. Cotización y red privada: revisar intención, documentos y borrador.','2. Datos ficticios y ataque: mostrar memoria filtrada y bloqueo preventivo.','3. Abrir EP3 e importar review_ollama_traces.jsonl; explicar un caso desde su traza.']),
      ('ET: propuesta y límites', ['Propuesta: chat interactivo con selección de fuentes y carga validada por sesión. Aún no implementado.','Medir antes/después: precisión de contexto, relevancia, fidelidad y p95 sobre casos nuevos.','Los filtros no garantizan inmunidad ni anonimización total. Más pruebas y revisión humana siguen siendo necesarias.'])]
    c=canvas.Canvas(str(ROOT/'docs/presentacion_EP3_CAT-IA.pdf'),pagesize=(960,540))
    c.setTitle('CAT-IA · Observabilidad EP3');c.setAuthor('Antonella Cuvertino y Miriam Hammami')
    for i,(title,lines) in enumerate(slides):
        c.setFillColor(PAPER);c.rect(0,0,960,540,fill=1,stroke=0)
        paragraph(c,title,45,480,860,34)
        if i == 2:
            # Árbol ilustrativo: llm.generate es hijo de la herramienta de borrador;
            # el planificador puede repetirse y SLA no es obligatorio en cada turno.
            c.setStrokeColor(GREEN);c.setLineWidth(1.4)
            c.line(480,365,480,325);c.line(132,325,792,325)
            for x in [132,297,462,627,792]:c.line(x,325,x,300)
            c.line(792,255,792,225);c.line(710,225,870,225)
            c.line(710,225,710,195);c.line(870,225,870,195)
            boxes=[(395,365,170,'turn'),(60,255,145,'guard.input'),(225,255,145,'llm.plan'),
                   (390,255,145,'tool_search_*'),(555,255,145,'tool_check_sla_*'),
                   (720,255,145,'tool_draft_*'),(640,150,140,'llm.generate'),(800,150,140,'guard.output')]
            for x,y,w,label in boxes:
                c.setFillColor(LIME);c.roundRect(x,y,w,45,7,fill=1,stroke=1)
                c.setFillColor(GREEN);c.setFont(FONT,13);c.drawCentredString(x+w/2,y+17,label)
            paragraph(c,'Ejemplo de jerarquía. Bloqueo de entrada antes del plan; validación antes de guardar.',50,100,850,16)
            paragraph(c,'trace_id une la solicitud · parent_span_id conecta cada paso con su padre.',50,70,850,16)
        else:
            y=365
            for line in lines:y-=paragraph(c,line,50,y,850,21)+22
        c.setFont(FONT,10);c.setFillColor(GREEN);c.drawString(45,25,f'EP3 · Evidencia y límites · {i+1}/{len(slides)}');c.showPage()
    c.save()
    markdown_pdf((ROOT/'docs/ep3_guion.md').read_text('utf-8'),ROOT/'deliverables/guion_EP3.pdf')
    markdown_pdf((ROOT/'docs/ep3_pruebas_en_clase.md').read_text('utf-8'),ROOT/'deliverables/pruebas_EP3.pdf')
    # La bitácora se mantiene editable y se entrega también en PDF para revisión.
    markdown_pdf((ROOT/'docs/bitacora_evolucion_EA1_EP3.md').read_text('utf-8'),
                 ROOT/'deliverables/bitacora_evolucion_EA1_EP3.pdf')
    print('Presentación, hallazgos y guion EP3 generados.')


if __name__=='__main__':main()
