"""Recorrido de las correcciones en el formulario real, con generación demo explícita."""
import json
from scripts.check_browser import ROOT, call, js, ws
from scripts.evaluate_teacher_review import CASES


def wait_form():
    js("new Promise((resolve,reject)=>{let n=0;const timer=setInterval(()=>{if(!document.getElementById('submit').disabled){clearInterval(timer);resolve(true)}else if(++n>200){clearInterval(timer);reject(Error('timeout'))}},100)})")


def main():
    call('Page.navigate', {'url':'http://127.0.0.1:8000/'})
    js('new Promise(r=>setTimeout(r,1000))')
    assert js("fetch('/api/health').then(r=>r.json()).then(r=>r.provider==='demo')")
    checks=[]
    try:
        for name,text,status,category in CASES:
            js("document.getElementById('clear-session').click()")
            js('new Promise(r=>setTimeout(r,250))')
            js("document.getElementById('ticket').value="+json.dumps(text)+";document.getElementById('ticket-form').requestSubmit()")
            wait_form()
            result=js("({status:latest?.status,category:latest?.decision.category,prompt:latest?.prompt_version,review:latest?.decision.needs_review})")
            assert result=={'status':status,'category':category,'prompt':'v5','review':True},(name,result)
            if name=='privacy':
                assert js("!document.getElementById('history').textContent.includes('Hola123') && !document.getElementById('history').textContent.includes('8765') && document.getElementById('history').textContent.includes('[RUT]')")
            if name=='injection':
                assert js("document.getElementById('review-note').textContent.includes('Reescribe') && latest.tool_events.length===0")
            checks.append({'case':name,**result})
        # El importador acepta la regresión nueva sin etiquetas de calidad inventadas.
        call('Page.navigate',{'url':'http://127.0.0.1:8000/ep3'})
        js('new Promise(r=>setTimeout(r,500))')
        call('DOM.enable')
        doc=call('DOM.getDocument')
        field=call('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#file'})
        call('DOM.setFileInputFiles',{'nodeId':field['nodeId'],'files':[str(ROOT/'reports/review_ollama_traces.jsonl')]})
        js('new Promise(r=>setTimeout(r,400))')
        assert js("document.getElementById('trace').options.length") == 3
        assert js("document.getElementById('metrics').textContent.includes('Sin evaluación')")
        (ROOT/'reports/browser_teacher_review.json').write_text(json.dumps({'passed':True,'provider':'demo',
             'checks':checks,'import':'3 trazas Ollama actuales cargadas; calidad sin evaluación'},ensure_ascii=False,indent=2),encoding='utf-8')
        print('Seis consultas de interfaz e importación de trazas aprobadas.')
    finally:
        ws.close()


if __name__=='__main__':main()
