"""Comprueba importación real de archivos, filtros, errores y visualización EP3 con Edge/CDP."""
import base64
import json
from scripts.check_browser import ROOT, call, js, ws


def main():
    call('Page.navigate',{'url':'http://127.0.0.1:8000/ep3'})
    js('new Promise(r=>setTimeout(r,1000))')
    call('DOM.enable')
    document=call('DOM.getDocument')
    field=call('DOM.querySelector',{'nodeId':document['root']['nodeId'],'selector':'#file'})
    call('DOM.setFileInputFiles',{'nodeId':field['nodeId'],'files':[str(ROOT/'reports/ep3_traces.jsonl')]})
    js('new Promise(r=>setTimeout(r,500))')
    assert js("document.getElementById('trace').options.length")==6
    assert js("document.getElementById('metrics').textContent.includes('Fidelidad')")
    js("document.getElementById('scenario').value='tool_failure';render()")
    assert js("document.getElementById('trace').options.length")==2
    assert js("document.getElementById('diagnosis').textContent.includes('ConnectError')")
    assert js("document.getElementById('tree').textContent.includes('Este turno · tokens conocidos')")
    js("document.getElementById('scenario').value='';render()")
    checks=['Archivo JSONL cargado mediante selector de archivos','Seis turnos y métricas de calidad visibles','Filtro y diagnóstico ConnectError correctos']
    for expression in ["parse('{broken')", "parse(JSON.stringify({...rows[0],latency_ms:-1}))",
                       "parse([rows[0],rows[0]].map(JSON.stringify).join('\\n'))"]:
        assert js("(()=>{try{"+expression+";return false}catch{return true}})()")
    checks.append('Rechaza JSON inválido, duración negativa y duplicados')
    for expression in [
        "parse(JSON.stringify({...rows[0],parent_span_id:rows[0].span_id}))",
        "parse(Array.from({length:101},(_,i)=>({...rows[0],span_id:String(i),parent_span_id:i?String(i-1):null})).map(JSON.stringify).join('\\n'))",
    ]:
        assert js("(()=>{try{"+expression+";return false}catch{return true}})()")
    checks.append('Rechaza ciclos y profundidad excesiva; muestra tokens por turno')
    call('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1300,'deviceScaleFactor':1,'mobile':False})
    shot=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
    (ROOT/'docs/ep3_dashboard.png').write_bytes(base64.b64decode(shot['data']))
    call('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
    assert js('document.documentElement.scrollWidth<=window.innerWidth')
    checks.append('Vista móvil sin desbordamiento')
    (ROOT/'reports/browser_ep3.json').write_text(json.dumps({'passed':True,'checks':checks},ensure_ascii=False,indent=2),encoding='utf-8')
    ws.close();print(checks)


if __name__=='__main__':main()
