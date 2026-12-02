"""Presentación EP3 editable: contenido Markdown y estilo visual de la evaluación 2."""

import re

from reportlab.lib import colors
from reportlab.pdfgen import canvas

from scripts.build_documents import BOLD, FONT, GREEN, LIME, MUTED, PAPER, ROOT
from scripts.build_ea2_documents import paragraph


def _box(c, x, y, width, height, label, value=None):
    """Tarjeta vectorial sencilla para que las cifras y pasos se lean en proyector."""
    c.setFillColor(colors.white)
    c.setStrokeColor(colors.HexColor('#cedccd'))
    c.roundRect(x, y, width, height, 10, fill=1, stroke=1)
    paragraph(c, label, x + 14, y + height - 18, width - 28, 15)
    if value is not None:
        c.setFillColor(GREEN)
        c.setFont(BOLD, 30)
        c.drawString(x + 14, y + 23, value)


def _arrow(c, x1, y, x2):
    c.setStrokeColor(colors.HexColor('#6b9d7c'))
    c.setLineWidth(1.8)
    c.line(x1, y, x2, y)
    c.line(x2, y, x2 - 7, y + 5)
    c.line(x2, y, x2 - 7, y - 5)


def _diagram(c):
    """Flujo por turno; cada etapa se instrumenta como span hijo de turn."""
    steps = [
        'Ticket y sesión', 'guard.input', 'Planificador',
        'RAG y SLA', 'Generación', 'guard.output',
    ]
    xs = [46, 192, 338, 484, 630, 776]
    for i, (x, label) in enumerate(zip(xs, steps)):
        _box(c, x, 260, 128, 84, label)
        if i < len(xs) - 1:
            _arrow(c, x + 128, 302, xs[i + 1] - 10)
    paragraph(c, 'turn es la raíz; trace_id une la consulta y parent_span_id enlaza los pasos.',
              55, 215, 850, 21)
    paragraph(c, 'Tras validar, el borrador se guarda en SQLite y un operador revisa las citas.',
              55, 165, 850, 19)


def _metric_cards(c, metrics):
    cards = [
        ('Mediana', f"{metrics['median_ms']/1000:.1f} s"),
        ('p95', f"{metrics['p95_ms']/1000:.1f} s"),
        ('Exactitud de categoría', f"{metrics['category_accuracy']:.0%}"),
        ('Consistencia de estado', f"{metrics['status_consistency']:.1%}"),
    ]
    for x, (label, value) in zip([48, 268, 488, 708], cards):
        _box(c, x, 278, 204, 112, label, value)


def _quality_cards(c, metrics):
    cards = [
        ('Fidelidad', metrics['faithfulness']),
        ('Precisión de contexto', metrics['context_precision']),
        ('Relevancia de respuesta', metrics['answer_relevancy']),
    ]
    for x, (label, value) in zip([48, 353, 658], cards):
        _box(c, x, 278, 254, 112, label, f'{value:.1%}')


def build_slides(metrics):
    """Genera 15 páginas desde la fuente revisable sin alterar las cifras históricas."""
    source = (ROOT / 'docs/15_presentacion_ep3.md').read_text(encoding='utf-8')
    sections = re.split(r'\n(?=## )', source)
    target = ROOT / 'docs/presentacion_EP3_CAT-IA.pdf'
    c = canvas.Canvas(str(target), pagesize=(960, 540))
    c.setTitle('CAT-IA · Evaluación Parcial 3')
    c.setAuthor('Antonella Cuvertino y Miriam Hammami')

    for index, section in enumerate(sections):
        lines = [line.strip() for line in section.splitlines() if line.strip()]
        title = lines[0].lstrip('# ')
        body = [line.removeprefix('- ') for line in lines[1:] if line.startswith('- ')]
        reference = next((line for line in lines if line.startswith('Fuente:')), '')
        special = next((line for line in lines if line.startswith('[')), '')
        cover = index == 0
        c.setFillColor(GREEN if cover else PAPER)
        c.rect(0, 0, 960, 540, fill=1, stroke=0)
        c.setFillColor(LIME if cover else GREEN)
        c.setFont(BOLD, 13)
        c.drawString(48, 490, 'CAT-IA / EXPERIENCIA 3')
        paragraph(c, title, 48, 445, 860, 39 if cover else 34,
                  colors.white if cover else GREEN)

        if cover:
            y = 330
            for line in body:
                y -= paragraph(c, line, 55, y, 840, 19, colors.white) + 18
        elif special == '[DIAGRAMA]':
            _diagram(c)
        elif special in {'[METRICAS]', '[TRIADA]'}:
            (_metric_cards if special == '[METRICAS]' else _quality_cards)(c, metrics)
            y = 238
            for line in body:
                y -= paragraph(c, line, 55, y, 850, 17) + 10
            if y < 75:
                raise ValueError(f'Diapositiva {index+1} demasiado extensa')
        else:
            y = 350
            for line in body:
                y -= paragraph(c, line, 55, y, 850, 21) + 16
            if y < 75:
                raise ValueError(f'Diapositiva {index+1} demasiado extensa')

        c.setFillColor(LIME if cover else MUTED)
        c.setFont(FONT, 9)
        if reference:
            paragraph(c, reference, 48, 61, 840, 9, MUTED)
        else:
            c.drawString(48, 51, 'Nexo TI · Organización ficticia · Revisión humana obligatoria')
        c.drawRightString(912, 24, f'{index+1} / {len(sections)}')
        c.showPage()
    c.save()
    return target
