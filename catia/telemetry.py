"""Spans JSONL terminados, jerárquicos y saneados; no guarda prompts ni respuestas."""
import contextvars
import functools
import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

current = contextvars.ContextVar('catia_span', default=None)
lock = threading.Lock()


def sanitize(value):
    """Enmascara PII también en errores importados; no equivale a anonimización total."""
    if isinstance(value, dict):
        return {k: '[SECRETO]' if re.fullmatch(r'(?i)(password|contraseña|clave|token|api[_-]?key|authorization)',k) else sanitize(v) for k,v in value.items()}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if not isinstance(value, str):
        return value
    value = re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[EMAIL]', value)
    value = re.sub(r'\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b', '[RUT]', value)
    value = re.sub(r'(?i)(password|contraseña|clave|token|api[_-]?key|authorization)\s*[:=]\s*\S+', r'\1=[SECRETO]', value)
    value = re.sub(r'(?i)\bBearer\s+\S+', 'Bearer [SECRETO]', value)
    return re.sub(r'\b(?:sk-|ghp_)[A-Za-z0-9_-]{15,}', '[SECRETO]', value)


def annotate(**values):
    """Añade métricas al span activo sin introducir contenido del ticket."""
    if current.get() is not None:
        current.get().update(values)


def traced(name):
    """Mide incluso excepciones; los tokens desconocidos son null, nunca cero inventado."""
    def decorate(fn):
        @functools.wraps(fn)
        def wrapped(*args, **kwargs):
            parent = current.get()
            if parent is None and args:
                parent = getattr(args[0], 'trace_parent', None)
            # CrewAI puede ejecutar herramientas en otro thread; el estado lleva el padre.
            if parent is None and name == 'tool' and len(args)>1:
                parent = getattr(args[1], 'trace_parent', None)
            row = {'schema_version':1, 'trace_id':parent['trace_id'] if parent else str(uuid4()),
                   'span_id':str(uuid4()), 'parent_span_id':parent['span_id'] if parent else None,
                   'name':str(args[0]) if name=='tool' else name,
                   'started_at':datetime.now(timezone.utc).isoformat(),
                   'scenario':os.getenv('CATIA_SCENARIO','interactive'),
                   'tokens_in':None, 'tokens_out':None, 'ok':True,
                   'error_type':None, 'error_message':None}
            token = current.set(row)
            start, cpu = time.perf_counter(), time.process_time()
            try:
                result = fn(*args, **kwargs)
                if name=='turn':
                    result['trace_id'] = row['trace_id']
                    row.update(status=result['status'], provider=result['mode'], model=result['model'])
                elif name=='tool' and isinstance(result,dict):
                    row.update({k:v for k,v in result.items() if k in {'count','status','category'}})
                return result
            except Exception as exc:
                row.update(ok=False,error_type=type(exc).__name__,error_message=(str(exc) or repr(exc))[:1500])
                raise
            finally:
                row['latency_ms'] = round((time.perf_counter()-start)*1000,3)
                row['process_cpu_ms'] = round((time.process_time()-cpu)*1000,3)
                current.reset(token)
                path=Path(os.getenv('CATIA_TRACE_FILE',str(Path(__file__).resolve().parents[1]/'runtime/traces.jsonl')))
                path.parent.mkdir(parents=True,exist_ok=True)
                with lock, path.open('a',encoding='utf-8') as stream:
                    stream.write(json.dumps(sanitize(row),ensure_ascii=False,allow_nan=False)+'\n')
        return wrapped
    return decorate
