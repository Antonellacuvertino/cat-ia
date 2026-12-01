// EP3: importar registros como datos, nunca como HTML ni código ejecutable.
const $=id=>document.getElementById(id);
let rows=[];
const node=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
function parse(text){
 if(text.length>10*1024*1024)throw Error('Máximo 10 MB.');
 const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/).filter(x=>x.trim());
 if(lines.length>20000)throw Error('Máximo 20000 spans.');
 const seen=new Set();
 const parsed=lines.map((line,i)=>{
  let r;try{r=JSON.parse(line);}catch{throw Error('JSON inválido en línea '+(i+1));}
  // El docente puede entregar el formato instrumentado original. Proyectamos
  // solo metadatos: input/output pueden contener tickets y datos personales.
  if(r&&r.schema_version===undefined&&r.ts!==undefined&&r.duration_ms!==undefined){
   if(!Number.isFinite(r.duration_ms)||r.duration_ms<0||!['ok','error'].includes(r.status)||
      !Number.isFinite(Date.parse(r.ts))||
      (r.input_tokens!=null&&(!Number.isInteger(r.input_tokens)||r.input_tokens<0))||
      (r.output_tokens!=null&&(!Number.isInteger(r.output_tokens)||r.output_tokens<0)))
    throw Error('Formato del docente inválido en línea '+(i+1));
   const output=r.output&&typeof r.output==='object'&&!Array.isArray(r.output)?r.output:{};
   const safeError=typeof r.error_type==='string'&&/^[A-Za-z][A-Za-z0-9_.]{0,63}$/.test(r.error_type)?r.error_type:'Error';
   r={schema_version:1,trace_id:r.trace_id,span_id:r.span_id,parent_span_id:r.parent_span_id,
      name:r.name,scenario:'Sin escenario etiquetado',started_at:r.ts,latency_ms:r.duration_ms,
      tokens_in:r.input_tokens??null,tokens_out:r.output_tokens??null,ok:r.status==='ok',
      error_type:r.status==='error'?safeError:null,
      error_message:r.status==='error'?'Mensaje omitido al importar para proteger los datos del ticket.':null,
      status:r.parent_span_id===null&&typeof output.status==='string'?output.status:r.status,
      category:r.parent_span_id===null&&typeof output.category==='string'?output.category:undefined,
      count:Number.isInteger(output.count)&&output.count>=0?output.count:undefined,
      source_ids:Array.isArray(output.source_ids)?output.source_ids.filter(id=>typeof id==='string'&&/^[A-Z0-9_:-]{1,100}$/.test(id)):undefined,
      model:typeof r.model==='string'?r.model:undefined,source_format:'docente'};
  }
  if(!r||typeof r!=='object'||['trace_id','span_id','name','scenario'].some(k=>typeof r[k]!=='string')||typeof r.ok!=='boolean'||!Number.isFinite(r.latency_ms)||r.latency_ms<0||!(r.parent_span_id===null||typeof r.parent_span_id==='string'))throw Error('Contrato inválido en línea '+(i+1));
  for(const k of ['tokens_in','tokens_out'])if(r[k]!==null&&(!Number.isInteger(r[k])||r[k]<0))throw Error('Tokens inválidos en línea '+(i+1));
  const key=r.trace_id+'/'+r.span_id;if(seen.has(key))throw Error('span_id duplicado en su traza');seen.add(key);return r;
 });
 // Los padres pueden aparecer después del hijo, pero deben existir y no formar ciclos.
 const map=new Map(parsed.map(r=>[r.trace_id+'/'+r.span_id,r]));
 const roots=new Set();
 for(const r of parsed){
  if(r.schema_version!==1||typeof r.started_at!=='string'||!Number.isFinite(Date.parse(r.started_at)))throw Error('Versión o fecha inválida');
  if(r.parent_span_id===null){if(roots.has(r.trace_id))throw Error('Más de una raíz por traza');roots.add(r.trace_id);}
  for(const k of ['error_type','error_message'])if(r[k]!==null&&typeof r[k]!=='string')throw Error('Error mal formado');
  if(r.quality)for(const k of ['faithfulness','context_precision','answer_relevancy'])if(r.quality[k]!==null&&(!Number.isFinite(r.quality[k])||r.quality[k]<0||r.quality[k]>1))throw Error('Calidad fuera de rango');
 }
 for(const r of parsed){let p=r;const chain=new Set();while(p){if(chain.has(p.span_id))throw Error('Ciclo en jerarquía');chain.add(p.span_id);if(chain.size>100)throw Error('Máximo 100 niveles por traza');if(p.parent_span_id===null)break;p=map.get(p.trace_id+'/'+p.parent_span_id);if(!p)throw Error('Padre ausente: archivo parcial o inválido');}}
 return parsed;
}
function clearResults(){rows=[];$('scenario').replaceChildren(new Option('Todos',''));for(const id of ['metrics','chart','trace','diagnosis','tree'])$(id).replaceChildren();$('file-status').textContent='';}
function load(text){try{const next=parse(text);rows=next;$('error').textContent='';$('scenario').replaceChildren(new Option('Todos',''),...[...new Set(rows.map(r=>r.scenario))].map(s=>new Option(s,s)));$('file-status').textContent='Archivo cargado: '+rows.filter(r=>r.parent_span_id===null).length+' turnos y '+rows.length+' spans. '+(rows.some(r=>r.source_format==='docente')?'Formato del docente; sin etiquetas de calidad ni categoría esperada.':'Formato CAT-IA v1.');render();}catch(e){clearResults();$('error').textContent=e.message;}}
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;if(f.size>10*1024*1024){clearResults();$('error').textContent='Máximo 10 MB';return;}load(await f.text());};
$('sample').onclick=async()=>{try{const r=await fetch('/api/ep3/sample');if(!r.ok)throw Error('Aún no se generó la evidencia.');load(await r.text());}catch(e){clearResults();$('error').textContent=e.message;}};
function quantile(a,q){if(!a.length)return null;const s=[...a].sort((a,b)=>a-b),p=(s.length-1)*q,i=Math.floor(p);return s[i]+(s[Math.ceil(p)]-s[i])*(p-i);}
function render(){
 const filtered=rows.filter(r=>!$('scenario').value||r.scenario===$('scenario').value);
 const roots=filtered.filter(r=>r.parent_span_id===null),lat=roots.map(r=>r.latency_ms);
 const failed=new Set(filtered.filter(r=>!r.ok).map(r=>r.trace_id));
 const known=filtered.filter(r=>r.tokens_in!==null),tokens=known.reduce((n,r)=>n+r.tokens_in,0);
 const out=filtered.filter(r=>r.tokens_out!==null).reduce((n,r)=>n+r.tokens_out,0);
 const cards=[['Turnos',roots.length],['Mediana ms',quantile(lat,.5)?.toFixed(1)??'N/D'],['p95 ms',quantile(lat,.95)?.toFixed(1)??'N/D'],['Trazas con error',roots.length?(100*roots.filter(r=>failed.has(r.trace_id)).length/roots.length).toFixed(1)+'%':'N/D'],['Tokens conocidos',tokens+' / '+out],['Spans con tokens',known.length+'/'+filtered.length]];
 const tagged=roots.filter(r=>typeof r.expected_category==='string'&&typeof r.category==='string');
 cards.push(['Exactitud categoría',tagged.length?(100*tagged.filter(r=>r.category===r.expected_category).length/tagged.length).toFixed(1)+'% · n='+tagged.length:'N/D']);
 const groups=new Map();for(const r of roots){if(r.evaluation_case){const key=(r.provider||'')+'/'+r.evaluation_case;groups.set(key,[...(groups.get(key)||[]),r]);}}
 const repeated=[...groups.values()].filter(g=>g.length>=2);
 cards.push(['Consistencia de estado',repeated.length?(100*repeated.filter(g=>g.every(r=>r.status===g[0].status)).length/repeated.length).toFixed(1)+'% · grupos='+repeated.length:'N/D']);
 for(const [k,label] of [['faithfulness','Fidelidad'],['context_precision','Precisión de contexto'],['answer_relevancy','Relevancia de respuesta']]){
  const scored=roots.filter(r=>Number.isFinite(r.quality?.[k]));
  cards.push([label,scored.length?(100*scored.reduce((n,r)=>n+r.quality[k],0)/scored.length).toFixed(1)+'% · n='+scored.length:'Sin evaluación']);
 }
 const cpus=roots.filter(r=>Number.isFinite(r.process_cpu_ms));
 cards.push(['CPU Python mediana ms',quantile(cpus.map(r=>r.process_cpu_ms),.5)?.toFixed(1)??'N/D']);
 $('metrics').replaceChildren(...cards.map(([k,v])=>{const d=node('div',k);d.className='metric';d.append(node('strong',v));return d;}));
 $('chart').replaceChildren(...roots.map(r=>{const d=node('div',r.trace_id.slice(0,8)+' · '+r.scenario+' · '+r.latency_ms.toFixed(1)+' ms');const b=document.createElement('div');b.className='bar';b.style.width=(100*r.latency_ms/Math.max(1,...lat))+'%';d.append(b);return d;}));
 $('trace').replaceChildren(...roots.map(r=>new Option(r.trace_id,r.trace_id)));showTrace();
}
function showTrace(){
 const group=rows.filter(r=>r.trace_id===$('trace').value),map=new Map(group.map(r=>[r.span_id,r]));
 const depth=r=>{let n=0;while(r.parent_span_id!==null){r=map.get(r.parent_span_id);n++;}return n;};
 const bad=group.filter(r=>!r.ok).sort((a,b)=>depth(b)-depth(a));
 $('diagnosis').textContent=bad.length?'Fallo más profundo: '+bad[0].span_id+' · '+bad[0].name+' · '+bad[0].error_type+' · '+bad[0].error_message:'No hay excepciones registradas. count=0 con ok=true significa búsqueda sin evidencia, no falla de red.';
 // Indexar los hijos evita recorrer toda la traza por cada nodo. La profundidad
 // se valida al cargar para que archivos externos no agoten la pila del navegador.
 const children=new Map();for(const r of group)children.set(r.parent_span_id,[...(children.get(r.parent_span_id)||[]),r]);
 const display=[];function visit(parent){for(const r of children.get(parent)||[]){display.push(r);visit(r.span_id);}}visit(null);
 const total=k=>group.reduce((n,r)=>n+(r[k]??0),0);
 const coverage=group.filter(r=>r.tokens_in!==null&&r.tokens_out!==null).length;
 const resource=node('p','Este turno · tokens conocidos entrada/salida: '+total('tokens_in')+' / '+total('tokens_out')+' · spans con ambos valores: '+coverage+'/'+group.length+'. Los valores desconocidos no están incluidos.');
 $('tree').replaceChildren(resource,...display.map(r=>{const d=document.createElement('div');d.className='span'+(r.ok?'':' failed');d.style.marginLeft=Math.min(depth(r)*18,100)+'px';d.append(node('strong',r.name+' · '+r.latency_ms+' ms · '+(r.ok?'ok':'error')),node('pre',JSON.stringify(r,null,2)));return d;}));
}
$('scenario').onchange=render;$('trace').onchange=showTrace;
