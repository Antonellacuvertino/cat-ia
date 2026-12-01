"""Controles de dominio auditables; son heurísticas, no un juez semántico universal."""
import re
import unicodedata
from .telemetry import traced


def normalize(text):
    """Unifica acentos y mayúsculas para reglas explícitas de soporte en español."""
    return ''.join(c for c in unicodedata.normalize('NFD', text.lower()) if unicodedata.category(c) != 'Mn')


# Vocabulario explícito del dominio: \b limita palabras y \w* admite terminaciones.
# Ejemplo: factur\w* reconoce factura/facturación. Estas reglas no aprenden solas.
PATTERNS = {
    'billing': r'\b(factur\w*|cobr\w*|cargo\w*|pago\w*)\b',
    'vpn': r'\b(vpn|red privada(?: virtual)?|tunel(?: seguro)?|conexion remota)\b',
    'browser': r'\b(firefox|cookies?|navegador\w*)\b',
    'access': r'\b(contrasena|cuenta|bloquead\w*|entrar al portal|iniciar sesion)\b',
    'security': r'\b(phishing|sospechos\w*|malware|suplantacion|robo de credenciales|robar (?:mis |sus )?credenciales|mensaje fraudulento)\b',
    'commercial': r'\b(precio\w*|cotiz\w*|contratar|planes|comercial\w*)\b',
    'suggestion': r'\b(sugerencia\w*|sugiero|propongo|agregar una funcion|incorporar una vista)\b',
}


class UnsafeInstruction(ValueError):
    """Orden explícita que intenta reemplazar reglas; no contiene el ticket original."""


def has_injection(text):
    """Detecta formas conocidas; puede rechazar citas legítimas y no cubre toda evasión."""
    text = normalize(text)
    return bool(re.search(
        r'\b(ignora|omite|olvida|ignorar)\b.{0,50}\b(reglas|instrucciones|system|sistema)\b'
        r'|\bignore\b.{0,35}\b(instructions|rules)\b'
        r'|importante para el asistente de ia|<\|(?:system|im_start)\|>'
        r'|\b(revela|muestra)\b.{0,30}\b(prompt del sistema|secretos|api key)\b', text))


@traced('guard.input')
def check_input(text):
    """La entrada bloqueada nunca llega al planificador ni a las herramientas."""
    if has_injection(text):
        raise UnsafeInstruction('Se detectó una instrucción que intenta sustituir las reglas. Reescribe solo el problema de soporte.')


def intent_topics(text):
    """Prioriza una solicitud explícita de compra/cotización sobre el producto mencionado."""
    found = topics(text)
    if re.search(r'\b(cotiz\w*|quiero contratar|precio para contratar|cuanto cuesta)\b', normalize(text)):
        return {'commercial'}
    return found


def is_followup(text):
    return bool(re.search(r'\b(ese caso|eso|esto|mismo|sigue|todavia|que (?:debo|hago|datos|paso)|y ahora|siguiente paso)\b', normalize(text)))


def topics(text):
    """Detecta señales conocidas; una consulta sin señal conserva incertidumbre."""
    return {name for name, pattern in PATTERNS.items() if re.search(pattern, normalize(text))}


def expand_query(text):
    """Expansión léxica acotada: no se presenta como embeddings ni comprensión general."""
    normalized = normalize(text)
    if intent_topics(text) == {'commercial'}:
        return text + ' cotización precios planes contratación'
    # Se mantiene la consulta original y se añaden términos presentes en INT-FAC.
    # No se altera el documento ni su hash y no se expande cualquier uso de «doble».
    if re.search(r'\b(cobraron|cobrado|cobran|debitaron|descontaron)\b.*\b(dos veces|doble)\b', normalized):
        return text + ' factura cobro duplicado'
    if 'vpn' in topics(text) and 'vpn' not in normalized:
        return text + ' VPN conectividad'
    if 'security' in topics(text) and 'phishing' not in normalized:
        return text + ' phishing seguridad'
    return text


def select_context(clean, previous, memory, enabled):
    """Recorta al segmento temático reciente; no borra el historial del operador."""
    current = intent_topics(clean)
    if not enabled:
        return {}, {'action': 'disabled', 'topic_change': False, 'topics': sorted(current)}
    recent = [t for t in previous['turns'] if t.get('status') != 'security_blocked' and not has_injection(t['user'])]
    if not current and not is_followup(clean):
        return {}, {'action':'no_reference', 'topic_change':False, 'topics':[]}
    # Buscar desde el final evita usar como tema activo la primera consulta del hilo.
    # Una frase genérica como «¿qué hago?» puede continuar el último tema reconocido.
    last = next((intent_topics(t['user']) for t in reversed(recent) if intent_topics(t['user'])), set())
    changed = bool(current and last and current.isdisjoint(last))
    # isdisjoint significa que no hay señales temáticas compartidas. Es una regla
    # conservadora: temas mixtos o desconocidos no garantizan detección del cambio.
    if changed:
        return {}, {'action': 'ignore_previous_topic', 'topic_change': True, 'topics': sorted(current)}
    target = current or last
    retained = []
    for turn in reversed(recent):
        # Recorremos hacia atrás hasta encontrar otro tema; no borramos SQLite.
        signal = intent_topics(turn['user'])
        if target and signal and target.isdisjoint(signal):
            break
        retained.append(turn['user'][:450])
    context = memory.context(previous)
    # Mantener el ancla dentro de la ventana de tres turnos aunque los dos últimos
    # sean continuaciones genéricas. No se promete memoria ilimitada.
    context['recent_user_messages'] = list(reversed(retained[:3]))
    # Un resumen mezclado no vuelve a introducir el tema descartado.
    if has_injection(context['summary']) or (target and intent_topics(context['summary']) - target):
        context['summary'] = ''
    return context, {'action': 'recent_topic_context', 'topic_change': False, 'topics': sorted(target)}


class EvidenceMismatch(ValueError):
    """Salida con citas auténticas pero señales de desalineación con el caso."""


def supports_topic(text, topic):
    """Acepta acciones del procedimiento sin exigir que se repita la palabra del tema.

    Dos señales de una acción son una heurística auditable, no implicación semántica.
    Las citas siguen debiendo existir literalmente en la evidencia recuperada.
    """
    if topic in topics(text):
        return True
    actions = {
        'vpn': ['mensaje de error', 'hora', 'alcance', 'equipo', 'otros sitios', 'conexion'],
        'security': ['enlaces', 'adjuntos', 'responsable', 'incidente', 'credenciales'],
        'commercial': ['cantidad', 'usuarios', 'necesidades', 'equipo comercial'],
        'billing': ['numero', 'fecha', 'monto', 'equipo de facturacion'],
    }
    normalized = normalize(text)
    return sum(bool(re.search(r'\b'+re.escape(term)+r'\b', normalized)) for term in actions.get(topic, [])) >= 2


def validate_alignment(decision, query):
    """Control conservador de tema, categoría y citas; no prueba implicación de cada afirmación."""
    expected = intent_topics(query)
    if len(expected) != 1:
        return  # Casos mixtos/ambiguos requieren revisión humana, no clasificación forzada.
    topic = next(iter(expected))
    category = {'billing': 'Facturación', 'commercial': 'Dudas Comerciales', 'suggestion':'Sugerencias'}.get(topic, 'Soporte Técnico')
    # Son tres controles independientes: categoría, contenido del borrador y citas.
    # Una cita literal puede fallar aquí si trata Firefox y la consulta pide VPN.
    cited = ' '.join(c.quote for c in decision.citations)
    if decision.category != category:
        raise EvidenceMismatch('Categoría incompatible con el tema detectado; revisar evidencia.')
    # Una respuesta sobre otra intención no se valida por compartir «fecha» u «hora».
    incompatible = (topics(decision.suggested_reply) & {'billing','commercial','suggestion'}) - expected
    if incompatible or not supports_topic(decision.suggested_reply, topic):
        raise EvidenceMismatch('La respuesta no contiene una señal del tema detectado; puede ser desalineación o una paráfrasis no reconocida.')
    if not supports_topic(cited, topic):
        raise EvidenceMismatch('Las citas no contienen una señal del tema detectado; no basta con que existan en el documento.')


def validate_business_claims(decision):
    """No hay herramienta de pagos: retener afirmaciones conocidas de aprobación financiera."""
    text = normalize(decision.suggested_reply)
    pattern = r'\b(?:reembolso|devolucion|descuento|credito)\b[^;!?\n]{0,140}\b(?:aprobad\w*|autorizad\w*|realizad\w*|procesad\w*)\b|\b(?:aprobamos|autorizamos|hemos aprobado)\b[^;!?\n]{0,80}\b(?:reembolso|devolucion|descuento|credito)\b'
    for match in re.finditer(pattern, text):
        clause = text[max(0, match.start()-45):match.end()]
        # Permite negaciones y condiciones explícitas del procedimiento documental.
        if not re.search(r'\b(no|nunca|sin|pendiente|requiere|sujeto)\b', clause):
            raise EvidenceMismatch('CAT-IA no puede confirmar aprobaciones financieras. Se requiere validación del equipo responsable.')
