# -*- coding: utf-8 -*-
"""
Capa de IA del bot:
- Gemini: clasifica la intención del mensaje libre y lee comprobantes de pago (visión).
- Claude: convierte lenguaje natural en productos del catálogo y responde preguntas del cliente.

Todas las funciones son "best effort": si falta la API key o falla la llamada,
regresan un valor neutro (None / lista vacía / "otro") para que bot.py pueda
caer de nuevo al flujo manual por números sin romperse.
"""
import os
import json
import base64
import requests

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5-20251001")

_claude = None
if ANTHROPIC_API_KEY:
    try:
        from anthropic import Anthropic
        _claude = Anthropic(api_key=ANTHROPIC_API_KEY)
    except Exception:
        _claude = None

INTENTS = ["agregar_producto", "ver_menu", "ver_carrito", "confirmar_pedido", "pregunta", "saludo", "otro"]


def _gemini_text(prompt, image_b64=None, mime_type=None, timeout=15):
    if not GEMINI_API_KEY:
        return None
    parts = [{"text": prompt}]
    if image_b64:
        parts.append({"inline_data": {"mime_type": mime_type, "data": image_b64}})
    try:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
            f"?key={GEMINI_API_KEY}",
            json={"contents": [{"parts": parts}]},
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


def _clean_json(raw):
    if raw is None:
        return None
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.replace("json\n", "").replace("json", "", 1) if raw.lower().startswith("json") else raw
    try:
        return json.loads(raw)
    except Exception:
        return None


def classify_intent(text):
    """Devuelve una de INTENTS. Si no hay Gemini configurado, regresa 'otro'."""
    prompt = (
        "Clasifica la intención de este mensaje de un cliente que le escribe por WhatsApp "
        "a un restaurante de sushi. Responde ÚNICAMENTE con una palabra de esta lista, sin explicación: "
        f"{', '.join(INTENTS)}.\n\nMensaje: \"{text}\""
    )
    out = _gemini_text(prompt)
    if not out:
        return "otro"
    out = out.strip().lower()
    for intent in INTENTS:
        if intent in out:
            return intent
    return "otro"


def parse_order_from_text(text, menu_flat):
    """
    menu_flat: lista de dicts {id, nombre, precio} del catálogo activo.
    Devuelve lista de {"item_id":, "cantidad":} que Claude identificó en el texto del cliente.
    """
    if not _claude:
        return []
    catalog = "\n".join(f"{m['id']} | {m['nombre']} | ${m['precio']}" for m in menu_flat)
    system = (
        "Eres el asistente de pedidos de Kuro Sushi. Dado un mensaje del cliente y el catálogo, "
        "identifica qué productos y cantidades quiere, usando SOLO los item_id que existen en el catálogo. "
        "Si el cliente no especifica cantidad, asume 1. "
        'Responde ÚNICAMENTE con JSON válido, sin texto adicional ni markdown, formato exacto: '
        '{"items": [{"item_id": "2.1", "cantidad": 2}]}. '
        'Si no identificas ningún producto del catálogo, responde {"items": []}.'
    )
    try:
        resp = _claude.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=500,
            system=system,
            messages=[{"role": "user", "content": f"Catálogo:\n{catalog}\n\nMensaje del cliente: \"{text}\""}],
        )
        data = _clean_json(resp.content[0].text)
        if not data:
            return []
        valid_ids = {m["id"] for m in menu_flat}
        return [it for it in data.get("items", []) if it.get("item_id") in valid_ids]
    except Exception:
        return []


def answer_question(text, menu_summary):
    """Respuesta conversacional breve para preguntas generales (ingredientes, recomendaciones, etc.)."""
    if not _claude:
        return None
    system = (
        "Eres el asistente de WhatsApp de Kuro Sushi, un restaurante de sushi. "
        "Responde en español, cálido y breve (máximo 3 líneas). No inventes productos que no "
        "estén en el menú que se te da. Si preguntan algo fuera de tema (no relacionado al restaurante), "
        "redirige amablemente al pedido."
    )
    try:
        resp = _claude.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=300,
            system=system,
            messages=[{"role": "user", "content": f"Menú disponible:\n{menu_summary}\n\nPregunta del cliente: {text}"}],
        )
        return resp.content[0].text.strip()
    except Exception:
        return None


def extract_receipt_info(image_bytes, mime_type, expected_total):
    """Lee una foto de comprobante SPEI y extrae los datos clave con Gemini Vision."""
    b64 = base64.b64encode(image_bytes).decode()
    prompt = (
        "Esta imagen es un comprobante de transferencia SPEI (banca mexicana). Extrae la información. "
        f"El monto esperado del pedido es ${expected_total}. "
        'Responde ÚNICAMENTE con JSON válido, sin texto adicional ni markdown, con este formato exacto: '
        '{"monto": 0.00, "fecha": "texto o null", "banco_emisor": "texto o null", '
        '"clave_rastreo": "texto o null", "coincide_monto": true, "legible": true}'
    )
    out = _gemini_text(prompt, image_b64=b64, mime_type=mime_type, timeout=25)
    return _clean_json(out)
