// Prueba independiente del navegador: requiere Node solo para verificar el frontend.
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

class Element {
  constructor() { this.children=[]; this.style={}; this.value=''; this._text=''; }
  replaceChildren(...items) {
    this.children=items; this._text='';
    this.value=items.length && 'value' in items[0] ? items[0].value : '';
  }
  append(...items) { this.children.push(...items); }
  set textContent(value) { this._text=String(value); this.children=[]; }
  get textContent() { return this._text+this.children.map(item=>item.textContent||'').join(''); }
}
class Option { constructor(label,value) { this.textContent=label; this.value=value; } }
const elements={};
const context={document:{
  getElementById:id=>elements[id]??(elements[id]=new Element()),
  createElement:()=>new Element(),
},Option};
vm.createContext(context);
vm.runInContext(fs.readFileSync('web/ep3.js','utf8'),context);

// Se comprueba el contrato propio existente y la sustitución de métricas anteriores.
context.load(fs.readFileSync('reports/ep3_traces.jsonl','utf8'));
assert(elements.metrics.textContent.includes('Turnos6'));
const trace='teacher-test';
const teacher=[
  {ts:'2026-11-30T12:00:00Z',trace_id:trace,span_id:'s2',parent_span_id:'s1',
   kind:'llm',name:'select_action',status:'error',duration_ms:60,
   input_tokens:null,output_tokens:null,error_type:'ReadTimeout',
   error_message:'No copiar usuario@example.com',input:'clave privada'},
  {ts:'2026-11-30T12:00:00Z',trace_id:trace,span_id:'s1',parent_span_id:null,
   kind:'turn',name:'ConversationAgent.run',status:'ok',duration_ms:80,
   input:{ticket:'RUT 12.345.678-9'},output:{status:'provider_error',category:'No determinado',
   suggested_reply:'Información privada'}},
].map(JSON.stringify).join('\n');
const projected=context.parse(teacher);
assert(projected.every(row=>!('input' in row)&&!('output' in row)));
assert.equal(projected[0].error_type,'ReadTimeout');
context.load(teacher);
assert(elements['file-status'].textContent.includes('1 turnos y 2 spans'));
assert(elements.metrics.textContent.includes('100.0%'));
assert(elements.metrics.textContent.includes('Sin evaluaci'));
assert(!elements.tree.textContent.includes('usuario@example.com'));
assert(!elements.metrics.textContent.includes('118686.5'));

// Un archivo inválido no deja visibles los números del archivo anterior.
context.load('{broken');
assert(elements.error.textContent.includes('JSON inv'));
assert.equal(elements.metrics.textContent,'');
assert.equal(elements['file-status'].textContent,'');
console.log('Importación EP3 y limpieza de métricas: OK');
