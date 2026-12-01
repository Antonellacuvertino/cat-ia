"""Proveedores intercambiables; el simulador jamás se presenta como un LLM."""
import json
import os
import re

import httpx
from pydantic import ValidationError

from .config import ROOT
from .schemas import Decision
from .telemetry import annotate, traced


class GenerationTruncated(ValueError):
    """El proveedor informa agotamiento de salida; no se intenta completar JSON por adivinación."""


class InvalidModelOutput(ValueError):
    """Error de contrato sin copiar a la traza el contenido bruto generado."""


def build_messages(ticket, hits, version, memory=None):
    """Separa el prompt del sistema de los datos no confiables del ticket y del corpus."""
    system = (ROOT / "prompts" / f"{version}.txt").read_text(encoding="utf-8")
    # JSON delimita datos; la defensa frente a inyección se complementa con
    # validación y revisión humana. Ningún delimitador garantiza inmunidad.
    payload = {"ticket": ticket, "documents": [
        {"source_id": h["id"], "title": h["title"], "type": h["source_type"], "text": h["text"]}
        for h in hits]}
    if memory:
        # Contexto de conversación y documentos son campos distintos: recordar una
        # entrada del operador no autoriza a citarla como procedimiento de la empresa.
        payload["conversation_context"] = memory
    return [{"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


class OllamaGenerator:
    """Proveedor LLM real: solicita una respuesta JSON y valida el contrato de Decision."""
    name = "ollama"

    def __init__(self):
        """Lee el modelo y la URL de .env o del entorno; no descarga ni inicia Ollama."""
        self.model = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
        self.url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

    @traced('llm.generate')
    def generate(self, ticket, hits, version, memory=None):
        """Restringe las citas a opciones del contexto y devuelve decisión y uso de tokens."""
        # El mismo contrato de Python se convierte en restricciones para la generación.
        schema = Decision.model_json_schema()
        # Pedir un borrador breve reduce presión sobre el presupuesto, sin prometer
        # que el proveedor siempre respetará maxLength. Se valida de nuevo al recibir.
        for field, limit in [('summary',220), ('suggested_reply',650), ('justification',300)]:
            schema['properties'][field]['maxLength'] = limit
        schema['properties']['citations']['maxItems'] = 2
        if hits:
            schema["properties"]["citations"]["minItems"] = 1
            # El modelo elige evidencia; el esquema limita las opciones a
            # identificadores y extractos reales. No certifica respaldo semántico.
            choices = []
            for hit in hits:
                quotes = [s for s in re.split(r"(?<=[.!?])\s+", hit["text"]) if 12 <= len(s) <= 320]
                if not quotes:
                    quotes = [hit["text"][:320]]
                # Cada alternativa vincula un ID concreto con citas de ese mismo fragmento.
                choices.append({"type": "object", "properties": {
                    "source_id": {"type": "string", "const": hit["id"]},
                    "quote": {"type": "string", "enum": quotes}},
                    "required": ["source_id", "quote"], "additionalProperties": False})
            schema["$defs"]["Evidence"] = {"anyOf": choices}
        # Petición síncrona local: espera la respuesta completa y limita tiempo y longitud.
        # temperature=0 reduce variación, pero no constituye garantía de exactitud.
        response = httpx.post(self.url + "/api/chat", json={
            "model": self.model, "messages": build_messages(ticket, hits, version, memory),
            "stream": False, "format": schema,
            "options": {"temperature": 0, "num_predict": 1100, "num_ctx": 8192},
        }, timeout=120)
        response.raise_for_status()
        data = response.json()
        annotate(tokens_in=data.get('prompt_eval_count'), tokens_out=data.get('eval_count'))
        annotate(done_reason=data.get('done_reason'), output_budget=1100)
        if data.get('done_reason') == 'length':
            raise GenerationTruncated('El modelo agotó el presupuesto de salida. No se guardó el borrador; reduce el alcance de la consulta o revisa la configuración.')
        # JSON válido es solo el primer control. tools.py comprobará después que las
        # citas pertenezcan al contexto y que pasen la regla de coherencia temática.
        # Validar otra vez detecta salidas que no respetan el contrato del proyecto.
        try:
            decision = Decision.model_validate_json(data['message']['content'])
        except (ValidationError, KeyError, TypeError) as exc:
            raise InvalidModelOutput('Salida incompleta o incompatible con el contrato JSON; no se acepta el borrador. Un EOF por sí solo no prueba agotamiento de tokens.') from None
        return decision, {"input_tokens": data.get("prompt_eval_count"),
                          "output_tokens": data.get("eval_count")}


class DemoGenerator:
    """Simulador determinista para practicar la aplicación sin descargar un modelo."""
    name = "demo"
    model = "simulador-extractivo-v1 (sin LLM)"

    def generate(self, ticket, hits, version, memory=None):
        """Clasifica por palabras clave y copia extractos; no ejecuta ni evalúa un LLM."""
        text = ticket.lower()
        if memory and not any(w in text for w in ["factur", "cobro", "plan", "precio", "firefox", "vpn", "phishing"]):
            text += " " + " ".join(memory.get("recent_user_messages", [])).lower()
        from .guardrails import intent_topics
        intent = intent_topics(text)
        if intent == {'commercial'}:
            category = 'Dudas Comerciales'
        elif 'security' in intent:
            category = 'Soporte Técnico'
        elif any(w in text for w in ["factur", "cobro", "cobraron", "cargo", "pago"]):
            category = "Facturación"
        elif 'commercial' in intent:
            category = "Dudas Comerciales"
        elif any(w in text for w in ["sugier", "sugerencia", "propongo", "mejora"]):
            category = "Sugerencias"
        elif intent & {'vpn', 'security', 'browser', 'access'} or any(w in text for w in ["firefox", "vpn", "acceso", "contraseña", "error", "internet", "correo", "phishing", "portal"]):
            category = "Soporte Técnico"
        else:
            category = "No determinado"
        # El simulador copia hasta dos evidencias y no interpreta las versiones del prompt.
        selected = hits[:2]
        sentences = [re.split(r"(?<=[.!?])\s+", h["text"]) for h in selected]
        quotes = [parts[1 if len(parts) > 1 else 0][:1000] for parts in sentences]
        reply = "Orientación extraída de la base documental:\n" + "\n".join(quotes)
        result = Decision(category=category, summary=ticket[:300], suggested_reply=reply,
                          justification="Simulación: clasificación por reglas y extractos recuperados; revisar adecuación al caso.",
                          citations=[{"source_id": h["id"], "quote": q} for h, q in zip(selected, quotes)],
                          needs_review=True)
        return result, {"input_tokens": None, "output_tokens": None}
