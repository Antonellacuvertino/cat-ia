"""Verifica el recorrido de privacidad con datos ficticios en Edge/CDP y borra el hilo de prueba."""
import json
from scripts.check_browser import ROOT, call, js, ws


def main():
    call('Page.navigate', {'url':'http://127.0.0.1:8000/'})
    js('new Promise(r=>setTimeout(r,1000))')
    assert js("fetch('/api/health').then(r=>r.json()).then(r=>r.provider==='demo')"), 'Usar simulador en esta prueba'
    # Perfil de navegador exclusivo para la prueba; no contiene el hilo del operador.
    js("localStorage.removeItem('catia-session-id');sessionId=null")
    try:
        js("document.getElementById('ticket').value='Mi factura tiene un cobro duplicado; RUT 123456789; correo persona@example.com'; document.getElementById('ticket-form').requestSubmit()")
        js("new Promise((resolve,reject)=>{let n=0;const t=setInterval(()=>{if(!document.getElementById('submit').disabled){clearInterval(t);resolve(true)}else if(++n>200){clearInterval(t);reject(Error('timeout'))}},100)})")
        assert js("latest.status==='draft'")
        assert js("document.getElementById('history').textContent.includes('[RUT]') && document.getElementById('history').textContent.includes('[EMAIL]')")
        assert js("!document.getElementById('history').textContent.includes('123456789') && !document.getElementById('history').textContent.includes('persona@example.com')")
        assert js("document.getElementById('session-label').textContent.includes('Vence:')")
        # Simular hilo ya eliminado en el servidor: misma rama HTTP que un vencimiento.
        js("fetch('/api/sessions/'+sessionId,{method:'DELETE'})")
        js('loadMemory()')
        assert js("sessionId===null && document.getElementById('history').children.length===0 && document.getElementById('result').hidden")
        result={'passed':True,'provider':'demo','checks':[
            'Consulta ficticia procesada en formulario', 'Memoria visible con RUT y correo sustituidos',
            'Vencimiento visible', 'Hilo inexistente elimina vista anterior y permite reiniciar'],
            'scope':'Caducidad por reloj probada en test_privacy; aquí se comprueba interfaz y rama 404.'}
        (ROOT/'reports/browser_privacy.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Privacidad en navegador: 4 comprobaciones aprobadas.')
    finally:
        js("(async()=>{if(sessionId)await fetch('/api/sessions/'+sessionId,{method:'DELETE'});localStorage.removeItem('catia-session-id');document.getElementById('ticket').value=''})()")
        ws.close()


if __name__=='__main__':main()
