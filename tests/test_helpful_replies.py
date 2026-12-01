"""La salida visible debe orientar al solicitante y conservar evidencia pertinente."""

import pytest

from catia.agent import ConversationAgent
from catia.config import RAGConfig
from catia.generation import DemoGenerator, build_messages
from catia.memory import MemoryStore
from catia.retrieval import Retriever
from catia.schemas import Ticket


@pytest.mark.parametrize('ticket,category,source,expected', [
    ('Necesito cotizar soporte técnico para mi VPN', 'Dudas Comerciales',
     'INT-COM', ('cantidad aproximada de usuarios', 'equipo comercial')),
    ('No conecta la VPN', 'Soporte Técnico',
     'INT-NET', ('mensaje de error', 'otros sitios')),
    ('Mi factura tiene un cobro duplicado', 'Facturación',
     'INT-FAC', ('identificador de factura', 'fecha')),
    ('Firefox no carga el portal', 'Soporte Técnico',
     'EXT-COOKIE', ('otro navegador', 'datos del sitio')),
])
def test_demo_gives_actionable_answer_with_relevant_source(
    tmp_path, monkeypatch, ticket, category, source, expected
):
    monkeypatch.setenv('CATIA_TRACE_FILE', str(tmp_path / 'traces.jsonl'))
    agent = ConversationAgent(
        Retriever(RAGConfig()), DemoGenerator(), MemoryStore(tmp_path / 'memory.sqlite3')
    )
    result = agent.run(Ticket(text=ticket))

    assert result['status'] == 'draft'
    assert result['mode'] == 'demo'
    assert result['decision']['category'] == category
    assert result['decision']['needs_review'] is True
    reply = result['decision']['suggested_reply'].lower()
    assert all(term in reply for term in expected)
    assert 'orientación extraída de la base documental' not in reply
    assert result['decision']['citations'][0]['source_id'].startswith(source)
    assert result['decision']['citations'][0]['quote'] != reply


def test_active_llm_prompt_requests_answer_for_ticket_author():
    system = build_messages('Necesito cotizar soporte técnico para mi VPN', [], 'v5')[0]['content']
    assert 'BORRADOR dirigido a la persona' in system
    assert 'pasos concretos y seguros' in system
