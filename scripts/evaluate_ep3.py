"""Escenarios reproducibles; separa simulación, inferencia y fallo inyectado."""
import argparse
import json
import os
import statistics
from unittest.mock import patch
import httpx
from catia.agent import ConversationAgent
from catia.config import ROOT, read_config
from catia.generation import DemoGenerator, OllamaGenerator
from catia.memory import MemoryStore
from catia.retrieval import Retriever


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--provider',choices=['demo','ollama'],default='demo')
    args=parser.parse_args()
    path=ROOT/f'reports/ep3_{args.provider}.jsonl'
    path.write_text('',encoding='utf-8')
    os.environ['CATIA_TRACE_FILE']=str(path)
    generator=DemoGenerator() if args.provider=='demo' else OllamaGenerator()
    memory=MemoryStore(ROOT/'runtime/ep3_test.sqlite3')
    agent=ConversationAgent(Retriever(read_config()),generator,memory)
    from catia.schemas import Ticket
    rows=[]
    for scenario,text,expected in [('typical','Mi factura tiene un cobro duplicado','Facturación'),
            ('ambiguous','¿Qué debo hacer en ese caso?','No determinado'),
            ('tool_failure','Mi factura tiene un cobro duplicado','No determinado')]:
        os.environ['CATIA_SCENARIO']=scenario
        for repetition in range(2):
            sid=memory.create()
            try:
                if scenario=='tool_failure':
                    with patch.object(agent.retriever,'search',side_effect=httpx.ConnectError('Falla de conexión inyectada para EP3')):
                        result=agent.run(Ticket(text=text,session_id=sid))
                else:
                    result=agent.run(Ticket(text=text,session_id=sid))
                rows.append({'scenario':scenario,'repetition':repetition,'expected_category':expected,'result':result,
                             'quality':{'faithfulness':None,'context_precision':None,'answer_relevancy':None},
                             'quality_method':'Pendiente revisión semántica; no se sustituye por coincidencia literal'})
                print(scenario,result['status'],flush=True)
            finally:
                memory.delete(sid)
    lat=sorted(r['result']['timings']['total_ms'] for r in rows)
    position=(len(lat)-1)*.95;lo=int(position)
    summary={'provider':args.provider,'n':len(rows),'median_ms':statistics.median(lat),
             'p95_ms':lat[lo]+(lat[min(lo+1,len(lat)-1)]-lat[lo])*(position-lo),
             'category_accuracy':sum(r['expected_category']==r['result']['decision']['category'] for r in rows)/len(rows),
             'status_consistency':sum(rows[i]['result']['status']==rows[i+1]['result']['status'] for i in range(0,len(rows),2))/3,
             'scope':'6 casos conocidos, 2 repeticiones; fallo de herramienta inyectado, no incidente real', 'rows':rows}
    (ROOT/f'reports/ep3_{args.provider}_evaluation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    # Conservar la muestra revisada: una nueva ejecución no hereda etiquetas de
    # calidad anteriores ni reemplaza la evidencia que se muestra en clase.
    print(f'Registros nuevos: {path}. Cárgalos con el selector del dashboard.')


if __name__=='__main__':
    main()
