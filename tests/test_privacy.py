"""Datos ficticios: filtrado antes del modelo, segunda barrera SQLite y caducidad."""
import asyncio
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from catia.agent import ConversationAgent
from catia.api import create_app, expire_history
from catia.config import RAGConfig
from catia.generation import DemoGenerator
from catia.memory import MemoryStore
from catia.privacy import redact_text, sanitize
from catia.retrieval import Retriever
from catia.schemas import Ticket


@pytest.mark.parametrize('rut', ['12.345.678-9', '12345678-9', '123456789',
    '1.234.567-K', '1234567k', '12 345 678 9', '12.345.678 – K', '12345678'])
def test_rut_variants(rut):
    assert redact_text(f'Mi RUT es {rut}; no conecta la VPN.') == 'Mi RUT es [RUT]; no conecta la VPN.'


def test_pii_patterns_preserve_question_and_technical_ids():
    original = ('nombre: Ana Prueba; dirección: Calle Ficticia 10; teléfono: +56 9 8765 4321; '
                'correo usuario@example.com; contraseña="dos palabras"; '
                'Authorization: Bearer tokenficticio; no conecta la VPN.')
    clean = redact_text(original)
    for raw in ['Ana Prueba', 'Calle Ficticia', '8765', 'usuario@example.com', 'dos palabras', 'tokenficticio']:
        assert raw not in clean
    assert 'no conecta la VPN' in clean and redact_text(clean) == clean
    technical = '12345678-abcd-4567-8912-123456789012 · 2026-12-01 · INT-FAC:0 · SLA 24 horas'
    assert redact_text(technical) == technical
    assert sanitize({'rut': '123456789', 'API_KEY': 'secreto', 'nested': ['12345678-9']}) == {
        'rut': '[RUT]', 'API_KEY': '[SECRETO]', 'nested': ['[RUT]']}


def decision():
    return {'category': 'Soporte Técnico', 'suggested_reply': 'Revise VPN. RUT 123456789 correo persona@example.com',
            'summary': 'RUT 12.345.678-9', 'justification': 'token=secretoejemplo', 'citations': []}


def test_sqlite_second_barrier_including_summary_and_draft(tmp_path):
    store = MemoryStore(tmp_path/'memory.sqlite3')
    sid = store.create()
    # Llamadas directas sin pasar por redact() del agente: comprueban el límite de escritura.
    for _ in range(5):
        store.append(sid, 'Mi RUT 123456789; VPN no conecta', decision(), 'draft')
    store.save_draft(sid, 'Mi correo persona@example.com; RUT 123456789', decision())
    with store.connect() as db:
        saved = str(db.execute('SELECT * FROM sessions').fetchall()) + str(db.execute('SELECT * FROM case_notes').fetchall())
    assert '[RUT]' in saved and '[EMAIL]' in saved and 'Entrada anterior' in saved
    for raw in ['123456789', '12.345.678-9', 'persona@example.com', 'secretoejemplo']:
        assert raw not in saved
        assert raw.encode() not in store.path.read_bytes()


def test_expiry_absolute_deletes_session_and_notes(tmp_path):
    now = [datetime(2026, 12, 1, tzinfo=timezone.utc)]
    store = MemoryStore(tmp_path/'memory.sqlite3', ttl_hours=24, clock=lambda: now[0])
    sid = store.create()
    deadline = store.get(sid)['expires_at']
    now[0] += timedelta(hours=23)
    store.append(sid, 'Mi factura tiene un cobro duplicado', decision(), 'draft')
    store.save_draft(sid, 'Revisar mi factura', decision())
    assert store.get(sid)['expires_at'] == deadline
    now[0] += timedelta(hours=1)
    with pytest.raises(KeyError): store.get(sid)
    with pytest.raises(KeyError): store.save_draft(sid, 'Revisar mi factura', decision())
    with store.connect() as db:
        assert db.execute('SELECT count(*) FROM sessions').fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM case_notes').fetchone()[0] == 0


def test_migrate_existing_database_and_remove_expired(tmp_path):
    path = tmp_path/'legacy.sqlite3'
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    active, expired = str(uuid4()), str(uuid4())
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE sessions (id TEXT PRIMARY KEY, summary TEXT, turns TEXT, count INTEGER, updated TEXT)')
        db.execute('CREATE TABLE case_notes (id TEXT PRIMARY KEY, session_id TEXT, user TEXT, draft TEXT)')
        for sid, date in [(active, now), (expired, now-timedelta(days=2))]:
            db.execute('INSERT INTO sessions VALUES (?, ?, ?, 1, ?)',
                       (sid, 'RUT 123456789', json.dumps([{'user':'persona@example.com'}]), date.isoformat()))
            db.execute('INSERT INTO case_notes VALUES (?, ?, ?, ?)', (str(uuid4()), sid, '123456789', json.dumps(decision())))
    store = MemoryStore(path, clock=lambda: now)
    assert store.get(active)['summary'] == 'RUT [RUT]'
    with pytest.raises(KeyError): store.get(expired)
    with store.connect() as db:
        rows = db.execute('SELECT * FROM case_notes').fetchall()
    assert len(rows) == 1 and '123456789' not in str(rows) and 'persona@example.com' not in str(rows)


def test_agent_filters_input_and_generated_output(tmp_path, monkeypatch):
    monkeypatch.setenv('CATIA_TRACE_FILE', str(tmp_path/'spans.jsonl'))
    class EchoWithPII(DemoGenerator):
        def generate(self, ticket, hits, version, memory=None):
            assert '123456789' not in ticket and '[RUT]' in ticket
            result, usage = super().generate(ticket, hits, version, memory)
            result.suggested_reply += ' RUT 123456789; correo persona@example.com.'
            return result, usage
    store = MemoryStore(tmp_path/'memory.sqlite3')
    agent = ConversationAgent(Retriever(RAGConfig()), EchoWithPII(), store, tmp_path/'traces')
    result = agent.run(Ticket(text='Mi factura tiene un cobro duplicado; RUT 123456789'))
    assert result['status'] == 'draft'
    assert '123456789' not in json.dumps(result) and 'persona@example.com' not in json.dumps(result)
    with store.connect() as db:
        assert 'persona@example.com' not in str(db.execute('SELECT * FROM case_notes').fetchall())
    assert '123456789' not in (tmp_path/'spans.jsonl').read_text('utf-8')


def test_invalid_api_input_does_not_echo_personal_data():
    with TestClient(create_app(Mock())) as client:
        result = client.post('/api/tickets/analyze', json={'text':'RUT 123456789 '+('x'*4000)})
    assert result.status_code == 422
    assert '123456789' not in result.text and 'input' not in result.json()['detail'][0]


def test_periodic_cleanup_without_requests(tmp_path):
    async def exercise():
        now = [datetime(2026, 12, 1, tzinfo=timezone.utc)]
        store = MemoryStore(tmp_path/'memory.sqlite3', clock=lambda: now[0])
        store.create()
        now[0] += timedelta(days=2)
        task = asyncio.create_task(expire_history(store, interval=.01))
        try:
            for _ in range(100):
                await asyncio.sleep(.01)
                with store.connect() as db:
                    if db.execute('SELECT count(*) FROM sessions').fetchone()[0] == 0:
                        return
            pytest.fail('No se ejecutó la limpieza periódica')
        finally:
            task.cancel()
            with pytest.raises(asyncio.CancelledError): await task
    asyncio.run(exercise())
