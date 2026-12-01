"""Revisión asistida de salidas guardadas: etiquetas ancladas a trace_id, no juez universal."""
import json
from catia.config import ROOT


def main():
    """Publica puntuaciones auditables; una ejecución nueva queda sin etiquetas hasta revisión."""
    path=ROOT/'reports/ep3_ollama_evaluation.json'
    data=json.loads(path.read_text('utf-8'))
    labels={
      '048481f8-5381-4458-8ca2-e058dc223d68': {
        'faithfulness':.5,'context_precision':1.,'answer_relevancy':.5,
        'claims': ['Pedir número de factura: respaldado por INT-FAC.',
                   'Corregir el error como resultado asegurado: no respaldado; la fuente condiciona la corrección a revisión.'],
        'reason':'1 de 2 afirmaciones respaldada; 1 de 1 fragmento relevante. Responde parcialmente: omite fecha, monto y derivación.'},
      'c6e524c8-9a00-4911-a0b4-1ee10af127f1': {
        'faithfulness':.5,'context_precision':0.,'answer_relevancy':0.,
        'claims':['Exigir versión más reciente: no respaldado.', 'Opción en barra lateral: no respaldado.',
                  'Gestionar datos en privacidad: respaldado.', 'Consultar guía del sitio: respaldado.'],
        'reason':'2 de 4 afirmaciones respaldadas. 0 de 1 fragmento relevante: la consulta genérica no menciona Firefox. Debía pedir aclaración.'}}
    labels['9f056852-f4cc-4677-bedf-e05fc82b6b28']=labels['c6e524c8-9a00-4911-a0b4-1ee10af127f1']
    index={}
    for row in data['rows']:
        trace=row['result']['trace_id']
        review=labels.get(trace)
        row['quality']={k:review[k] if review else None for k in ['faithfulness','context_precision','answer_relevancy']}
        row['quality_method']='Revisión asistida por Codex, 01/12/2026; pendiente validación independiente de las estudiantes'
        if review: row['review_evidence']=review
        index[trace]=row
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    spans=[json.loads(line) for line in (ROOT/'reports/ep3_ollama.jsonl').read_text('utf-8').splitlines()]
    for span in spans:
        if span['parent_span_id'] is None and span['trace_id'] in index:
            row=index[span['trace_id']]
            span.update(quality=row['quality'],quality_method=row['quality_method'],
                category=row['result']['decision']['category'],expected_category=row['expected_category'],
                evaluation_case=row['scenario'],repetition=row['repetition'])
            if 'review_evidence' in row: span['review_evidence']=row['review_evidence']
    (ROOT/'reports/ep3_traces.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in spans),encoding='utf-8')
    print('Revisadas',len(labels),'salidas; las abstenciones conservan calidad null.')


if __name__=='__main__': main()
