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
    """Simulador de respuestas guiadas por procedimientos; no realiza inferencia LLM."""
    name = "demo"
    model = "simulador-guiado-v2 (sin LLM)"

    def generate(self, ticket, hits, version, memory=None):
        """Redacta una orientación de plantilla cuando la fuente pertinente fue recuperada."""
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
        # La respuesta se apoya en un procedimiento realmente recuperado. Si el
        # documento esperado no está en hits, pedimos aclaración sin prometer pasos.
        from .guardrails import normalize
        preferred = ('INT-COM' if category == 'Dudas Comerciales' else
                     'INT-FAC' if category == 'Facturación' else
                     'INT-SUG' if category == 'Sugerencias' else
                     'INT-SEC' if 'security' in intent else
                     'INT-NET' if 'vpn' in intent else
                     'INT-ACC' if 'access' in intent else
                     'EXT-COOKIE' if 'browser' in intent else None)
        matched = [h for h in hits if h['doc_id'] == preferred]
        selected = matched[:1] if matched else hits[:1]
        # Elegimos una oración que respalde la acción sugerida, no solo la
        # oración que define la categoría del ticket. La cita sigue siendo literal.
        evidence_terms = {
            'INT-COM': 'solicitar cantidad aproximada',
            'INT-FAC': 'registrar el identificador de factura',
            'INT-SUG': 'recoger el problema',
            'INT-SEC': 'no abrir enlaces',
            'INT-NET': 'registrar mensaje de error',
            'INT-ACC': 'utilizar la opción recuperar contraseña',
            'EXT-COOKIE': 'firefox permite eliminar los datos',
        }
        quotes = []
        for hit in selected:
            parts = re.split(r"(?<=[.!?])\s+", hit['text'])
            target = evidence_terms.get(hit['doc_id'], '')
            chosen = next((part for part in parts if target and target in part.lower()),
                          parts[1 if len(parts) > 1 else 0])
            quotes.append(chosen[:1000])
        if not matched:
            reply = 'Para orientarte con precisión, indícanos el servicio afectado, qué ocurrió y el mensaje de error. Un operador revisará el caso y las fuentes disponibles.'
        elif category == 'Dudas Comerciales':
            service = 'soporte técnico para tu VPN' if 'vpn' in intent or 'vpn' in normalize(ticket) else 'el servicio solicitado'
            reply = (f'Podemos revisar tu solicitud de cotización de {service}. '
                     'Indícanos la cantidad aproximada de usuarios y tus necesidades generales. '
                     'Derivaremos esos datos al equipo comercial para preparar una propuesta; todavía no podemos confirmar un precio.')
        elif category == 'Facturación':
            reply = ('Para revisar el cobro de tu factura, indícanos el identificador de factura, '
                     'la fecha y el monto del cargo, sin compartir datos completos de tu tarjeta. '
                     'Derivaremos el caso a Facturación para contrastar los registros; cualquier corrección depende de esa revisión.')
        elif category == 'Sugerencias':
            reply = ('Gracias por tu sugerencia. Cuéntanos qué problema resolvería, a quién beneficiaría '
                     'y un ejemplo de uso. La enviaremos al responsable de producto para evaluación, '
                     'sin prometer una fecha de implementación.')
        elif 'security' in intent:
            reply = ('Si recibiste un mensaje sospechoso o un posible phishing, no abras sus enlaces ni adjuntos. '
                     'Comunica el incidente al responsable de seguridad por el canal interno e indica la hora y una descripción general. '
                     'No envíes contraseñas ni tokens.')
        elif 'vpn' in intent:
            reply = ('Para revisar la VPN, indícanos el mensaje de error, la hora y el equipo afectado. '
                     'Comprueba si otros sitios funcionan e indica si el problema afecta a más personas. '
                     'No desactives el firewall ni cambies el proxy administrado; el equipo técnico revisará los antecedentes.')
        elif 'access' in intent:
            reply = ('Para recuperar el acceso al portal, usa la opción «Recuperar contraseña» de la página oficial. '
                     'Si la cuenta sigue bloqueada, indícanos el mensaje de error y la hora del intento para derivarlo a Soporte Técnico. '
                     'No compartas tu contraseña actual ni códigos de un solo uso.')
        else:
            reply = ('Si el portal falla solo en Firefox, comprueba primero si abre en otro navegador. '
                     'En Firefox puedes revisar los datos del sitio desde el control junto a la dirección '
                     'o desde la configuración de privacidad, y borrar solo los del portal afectado. '
                     'Esto puede cerrar tu sesión. Si continúa el error, indícanos el sitio, la hora y el mensaje mostrado.')
        result = Decision(category=category, summary=ticket[:300], suggested_reply=reply,
                          justification="Simulación: orientación de plantilla basada en el procedimiento citado; revisar adecuación al caso.",
                          citations=[{"source_id": h["id"], "quote": q} for h, q in zip(selected, quotes)],
                          needs_review=True)
        return result, {"input_tokens": None, "output_tokens": None}
