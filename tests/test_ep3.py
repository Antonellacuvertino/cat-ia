"""Seguridad, jerarquía y duración incluso ante una validación fallida."""
import json
import time
import pytest
from catia.telemetry import traced, sanitize


def test_nested_failure_and_redaction(tmp_path,monkeypatch):
    path=tmp_path/'trace.jsonl';monkeypatch.setenv('CATIA_TRACE_FILE',str(path))
    @traced('child')
    def child():
        time.sleep(.002)
        raise ConnectionError('persona@example.com RUT 12.345.678-9 clave=abc')
    @traced('parent')
    def parent():
        child()
    with pytest.raises(ConnectionError): parent()
    rows=[json.loads(x) for x in path.read_text('utf-8').splitlines()]
    assert rows[0]['parent_span_id']==rows[1]['span_id']
    assert rows[0]['trace_id']==rows[1]['trace_id']
    assert rows[0]['latency_ms']>0 and rows[0]['error_type']=='ConnectionError'
    assert 'example.com' not in path.read_text() and 'abc' not in path.read_text()


def test_sanitize_nested():
    assert sanitize({'error':['token=secret','x@y.cl']})=={'error':['token=[SECRETO]','[EMAIL]']}


def test_generation_timer_survives_validation_failure(tmp_path,monkeypatch):
    from catia.agent import ConversationAgent
    from catia.memory import MemoryStore
    from catia.retrieval import Retriever
    from catia.config import read_config
    from catia.generation import DemoGenerator
    from catia.schemas import Ticket
    from catia.guardrails import EvidenceMismatch
    import catia.tools
    monkeypatch.setenv('CATIA_TRACE_FILE',str(tmp_path/'spans.jsonl'))
    def reject(*args): raise EvidenceMismatch('Error de validación controlado')
    monkeypatch.setattr(catia.tools,'validate_alignment',reject)
    agent=ConversationAgent(Retriever(read_config()),DemoGenerator(),MemoryStore(tmp_path/'memory.sqlite3'))
    result=agent.run(Ticket(text='Mi factura tiene un cobro duplicado'))
    assert result['status']=='evidence_mismatch' and result['timings']['generation_ms']>0


def test_rate_limit(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from catia.api import create_app
    from unittest.mock import Mock
    monkeypatch.setenv('CATIA_REQUESTS_PER_MINUTE','1')
    agent=Mock();agent.run.return_value={'status':'draft'}
    with TestClient(create_app(agent)) as client:
        assert client.post('/api/tickets/analyze',json={'text':'Mi factura tiene cobro duplicado'}).status_code==200
        assert client.post('/api/tickets/analyze',json={'text':'Mi factura tiene cobro duplicado'}).status_code==429
