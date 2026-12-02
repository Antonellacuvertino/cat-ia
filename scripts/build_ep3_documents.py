"""Genera hallazgos y diapositivas EP3 desde evidencia, sin fabricar una evaluación nueva."""
import json
import statistics
import xml.etree.ElementTree as ET
from scripts.build_documents import ROOT, markdown_pdf
from scripts.ep3_slides import build_slides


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
    # La presentaci?n se genera desde docs/15_presentacion_ep3.md para que
    # el texto sea revisable por las estudiantes antes de exportar el PDF.
    build_slides({
        'median_ms': median_ms,
        'p95_ms': p95_ms,
        'category_accuracy': data['category_accuracy'],
        'status_consistency': data['status_consistency'],
        **{key: sum(values)/len(values) for key, values in quality.items()},
    })
    markdown_pdf((ROOT/'docs/ep3_guion.md').read_text('utf-8'),ROOT/'deliverables/guion_EP3.pdf')
    markdown_pdf((ROOT/'docs/ep3_pruebas_en_clase.md').read_text('utf-8'),ROOT/'deliverables/pruebas_EP3.pdf')
    # La bitácora se mantiene editable y se entrega también en PDF para revisión.
    markdown_pdf((ROOT/'docs/bitacora_evolucion_EA1_EP3.md').read_text('utf-8'),
                 ROOT/'deliverables/bitacora_evolucion_EA1_EP3.pdf')
    print('Presentación, hallazgos y guion EP3 generados.')


if __name__=='__main__':main()
