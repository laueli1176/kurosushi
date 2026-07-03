# -*- coding: utf-8 -*-
"""
Kuro Sushi - Bot de pedidos por WhatsApp (Twilio) + Panel admin
"""
import os
import time
import requests
from flask import Flask, request, jsonify, send_from_directory
from twilio.twiml.messaging_response import MessagingResponse

import db
import menu_data
import ai

app = Flask(__name__)
db.init_db()

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "kuro2026")  # cámbialo en Railway (variables de entorno)

TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")

SPEI_CLABE = os.environ.get("SPEI_CLABE", "000000000000000000")
SPEI_BANCO = os.environ.get("SPEI_BANCO", "Tu Banco")
SPEI_BENEFICIARIO = os.environ.get("SPEI_BENEFICIARIO", "Kuro Sushi")

RECEIPTS_DIR = os.environ.get("RECEIPTS_DIR", "receipts")
os.makedirs(RECEIPTS_DIR, exist_ok=True)


# ---------------------------------------------------------------
# Helpers de menú (aplican overrides guardados desde el panel admin)
# ---------------------------------------------------------------

def effective_item(item):
    overrides = db.get_overrides()
    ov = overrides.get(item["id"])
    precio = item["precio"]
    activo = True
    if ov:
        if ov["precio"] is not None:
            precio = ov["precio"]
        activo = ov["activo"]
    return {**item, "precio": precio, "activo": activo}


def get_categories_text():
    lines = ["🍣 *KURO SUSHI* 🍣", "", "Elige una categoría escribiendo el número:"]
    for cid, cat in menu_data.MENU.items():
        lines.append(f"{cid}️⃣ {cat['nombre']}")
    lines.append("")
    lines.append("Escribe *carrito* para ver tu pedido en cualquier momento.")
    return "\n".join(lines)


def get_items_text(cat_id):
    cat = menu_data.get_category(cat_id)
    if not cat:
        return None
    lines = [f"*{cat['nombre']}*", ""]
    for item in cat["items"]:
        eff = effective_item(item)
        if not eff["activo"]:
            continue
        lines.append(f"*{eff['id']}* - {eff['nombre']} — ${eff['precio']:.0f}")
        if eff["desc"]:
            lines.append(f"   _{eff['desc']}_")
    lines.append("")
    lines.append("Escribe el número del producto (ej. " + cat["items"][0]["id"] + ") para agregarlo.")
    lines.append("Escribe *0* para regresar al menú de categorías.")
    return "\n".join(lines)


def get_cart_text(cart):
    if not cart:
        return "🛒 Tu carrito está vacío. Escribe *menu* para ver las categorías."
    lines = ["🛒 *Tu pedido:*", ""]
    total = 0
    for line_item in cart:
        subtotal = line_item["precio"] * line_item["cantidad"]
        total += subtotal
        lines.append(f"• {line_item['cantidad']}x {line_item['nombre']} — ${subtotal:.0f}")
    lines.append("")
    lines.append(f"*Total: ${total:.0f}*")
    lines.append("")
    lines.append("Escribe *confirmar* para finalizar tu pedido, *menu* para seguir agregando, o *vaciar* para borrar el carrito.")
    return "\n".join(lines)


def cart_total(cart):
    return sum(li["precio"] * li["cantidad"] for li in cart)


def flat_active_menu():
    """Lista plana de productos activos (aplica overrides) para dársela a la IA como catálogo."""
    flat = []
    for cat in menu_data.MENU.values():
        for item in cat["items"]:
            eff = effective_item(item)
            if eff["activo"]:
                flat.append({"id": eff["id"], "nombre": eff["nombre"], "precio": eff["precio"]})
    return flat


def menu_summary_text():
    lines = []
    for cat in menu_data.MENU.values():
        for item in cat["items"]:
            eff = effective_item(item)
            if eff["activo"]:
                lines.append(f"{eff['nombre']} — ${eff['precio']:.0f}: {eff['desc']}")
    return "\n".join(lines)


def add_items_to_cart(cart, matched_items):
    """matched_items: [{'item_id':, 'cantidad':}] proveniente de Claude. Regresa (cart, resumen_agregado)."""
    agregados = []
    for mi in matched_items:
        item = menu_data.get_item_by_id(mi.get("item_id", ""))
        if not item:
            continue
        eff = effective_item(item)
        if not eff["activo"]:
            continue
        qty = int(mi.get("cantidad") or 1)
        found = False
        for li in cart:
            if li["item_id"] == eff["id"]:
                li["cantidad"] += qty
                found = True
                break
        if not found:
            cart.append({"item_id": eff["id"], "nombre": eff["nombre"], "precio": eff["precio"], "cantidad": qty})
        agregados.append(f"{qty}x {eff['nombre']}")
    return cart, agregados


def download_twilio_media(media_url):
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN):
        return None
    try:
        r = requests.get(media_url, auth=(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN), timeout=20)
        r.raise_for_status()
        return r.content
    except Exception:
        return None


# ---------------------------------------------------------------
# Webhook de WhatsApp (Twilio)
# ---------------------------------------------------------------

@app.route("/webhook", methods=["POST"])
def webhook():
    from_number = request.form.get("From", "")
    body = (request.form.get("Body") or "").strip()
    body_lower = body.lower()

    state = db.get_session(from_number)
    if state is None:
        state = {"step": "categoria", "cart": []}

    resp = MessagingResponse()
    msg = resp.message()

    # Comandos globales
    if body_lower in ("cancelar",):
        db.clear_session(from_number)
        msg.body("Pedido cancelado. Escribe *menu* cuando quieras empezar de nuevo. 🍣")
        return str(resp)

    if body_lower in ("menu", "hola", "inicio", "buenas", "buenos dias", "buenas tardes"):
        state = {"step": "categoria", "cart": state.get("cart", [])}
        db.save_session(from_number, state)
        msg.body(get_categories_text())
        return str(resp)

    if body_lower == "carrito":
        msg.body(get_cart_text(state.get("cart", [])))
        db.save_session(from_number, state)
        return str(resp)

    if body_lower == "vaciar":
        state["cart"] = []
        state["step"] = "categoria"
        db.save_session(from_number, state)
        msg.body("Carrito vaciado. " + get_categories_text())
        return str(resp)

    step = state.get("step", "categoria")

    # ---------------- Paso: eligiendo categoría ----------------
    if step == "categoria":
        if body_lower == "confirmar" and state.get("cart"):
            state["step"] = "checkout_tipo"
            db.save_session(from_number, state)
            msg.body("¿Tu pedido es para *recoger* en tienda o a *domicilio*?")
            return str(resp)

        cat = menu_data.get_category(body.strip())
        if cat:
            state["step"] = "item"
            state["current_cat"] = body.strip()
            db.save_session(from_number, state)
            msg.body(get_items_text(body.strip()))
            return str(resp)

        # No fue un número de categoría válido -> probamos entender lenguaje natural con IA
        intent = ai.classify_intent(body)

        if intent == "ver_carrito":
            msg.body(get_cart_text(state.get("cart", [])))
            db.save_session(from_number, state)
            return str(resp)

        if intent == "confirmar_pedido" and state.get("cart"):
            state["step"] = "checkout_tipo"
            db.save_session(from_number, state)
            msg.body("¿Tu pedido es para *recoger* en tienda o a *domicilio*?")
            return str(resp)

        if intent == "agregar_producto":
            matched = ai.parse_order_from_text(body, flat_active_menu())
            if matched:
                cart, agregados = add_items_to_cart(state.get("cart", []), matched)
                state["cart"] = cart
                db.save_session(from_number, state)
                msg.body("✅ Agregado: " + ", ".join(agregados) + "\n\n" + get_cart_text(cart))
                return str(resp)
            # no se pudo identificar ningún producto -> cae al mensaje de ayuda de abajo

        if intent in ("pregunta", "saludo", "otro"):
            respuesta_ia = ai.answer_question(body, menu_summary_text())
            if respuesta_ia:
                msg.body(respuesta_ia + "\n\nEscribe *menu* para ver las categorías o dime qué rollo quieres pedir 🍣")
                db.save_session(from_number, state)
                return str(resp)

        msg.body("No entendí esa opción 🤔\n\n" + get_categories_text())
        return str(resp)

    # ---------------- Paso: eligiendo producto dentro de categoría ----------------
    if step == "item":
        if body.strip() == "0":
            state["step"] = "categoria"
            db.save_session(from_number, state)
            msg.body(get_categories_text())
            return str(resp)

        item = menu_data.get_item_by_id(body.strip())
        if item:
            eff = effective_item(item)
            if not eff["activo"]:
                msg.body("Ese producto no está disponible por el momento. Elige otro número.")
                return str(resp)
            state["step"] = "cantidad"
            state["current_item"] = eff
            db.save_session(from_number, state)
            msg.body(f"¿Cuántas órdenes de *{eff['nombre']}* (${eff['precio']:.0f} c/u) quieres? Escribe un número.")
        else:
            msg.body("No reconocí ese producto. " + get_items_text(state.get("current_cat", "1")))
        return str(resp)

    # ---------------- Paso: cantidad ----------------
    if step == "cantidad":
        if body.strip().isdigit() and int(body.strip()) > 0:
            qty = int(body.strip())
            item = state["current_item"]
            cart = state.get("cart", [])
            # si ya existe el mismo item, suma cantidad
            found = False
            for li in cart:
                if li["item_id"] == item["id"]:
                    li["cantidad"] += qty
                    found = True
                    break
            if not found:
                cart.append({
                    "item_id": item["id"],
                    "nombre": item["nombre"],
                    "precio": item["precio"],
                    "cantidad": qty,
                })
            state["cart"] = cart
            state["step"] = "categoria"
            db.save_session(from_number, state)
            msg.body(
                f"✅ Agregado: {qty}x {item['nombre']}\n\n"
                + get_cart_text(cart)
                + "\n\nEscribe *menu* para seguir viendo categorías."
            )
        else:
            msg.body("Por favor escribe solo el número de piezas/órdenes que quieres (ej. 1, 2, 3...).")
        return str(resp)

    # ---------------- Checkout: tipo de entrega ----------------
    if step == "checkout_tipo":
        if "recoger" in body_lower:
            state["delivery_type"] = "recoger"
            state["step"] = "checkout_nombre"
            db.save_session(from_number, state)
            msg.body("Perfecto, pasas a recoger a la tienda. ¿A nombre de quién hacemos el pedido?")
        elif "domicilio" in body_lower:
            state["delivery_type"] = "domicilio"
            state["step"] = "checkout_direccion"
            db.save_session(from_number, state)
            msg.body("¿Cuál es la dirección de entrega?")
        else:
            msg.body("Por favor escribe *recoger* o *domicilio*.")
        return str(resp)

    if step == "checkout_direccion":
        state["address"] = body.strip()
        state["step"] = "checkout_nombre"
        db.save_session(from_number, state)
        msg.body("¿A nombre de quién hacemos el pedido?")
        return str(resp)

    if step == "checkout_nombre":
        state["customer_name"] = body.strip()
        state["step"] = "checkout_pago"
        db.save_session(from_number, state)
        total = cart_total(state.get("cart", []))
        msg.body(
            f"Total a pagar: *${total:.0f}*\n\n¿Cómo prefieres pagar?\n"
            "Escribe *efectivo* (pagas al recibir/recoger) o *transferencia* (SPEI)."
        )
        return str(resp)

    if step == "checkout_pago":
        if "efect" in body_lower or "tarjeta" in body_lower or "contra entrega" in body_lower:
            state["payment_method"] = "efectivo"
            state["step"] = "checkout_confirmar"
            db.save_session(from_number, state)
            cart = state.get("cart", [])
            resumen = get_cart_text(cart)
            tipo = state.get("delivery_type", "recoger")
            extra = f"\n📍 Entrega a domicilio: {state.get('address', '')}" if tipo == "domicilio" else "\n🏬 Pasas a recoger a tienda"
            msg.body(
                f"{resumen}\n\nCliente: {state['customer_name']}{extra}\n💵 Pago: efectivo al recibir\n\n"
                "Escribe *sí* para confirmar el pedido o *cancelar* para cancelarlo."
            )
        elif "transfer" in body_lower or "spei" in body_lower:
            state["payment_method"] = "spei"
            state["step"] = "esperando_comprobante"
            db.save_session(from_number, state)
            total = cart_total(state.get("cart", []))
            msg.body(
                "🏦 *Datos para tu transferencia SPEI:*\n\n"
                f"Banco: {SPEI_BANCO}\n"
                f"CLABE: {SPEI_CLABE}\n"
                f"Beneficiario: {SPEI_BENEFICIARIO}\n"
                f"Monto: ${total:.0f}\n\n"
                f"En el concepto escribe tu nombre: *{state['customer_name']}*\n\n"
                "Cuando hayas transferido, envía aquí mismo la *foto o captura del comprobante* 📸"
            )
        else:
            msg.body("Por favor escribe *efectivo* o *transferencia*.")
        return str(resp)

    if step == "checkout_confirmar":
        if body_lower in ("si", "sí", "confirmar", "confirmo"):
            cart = state.get("cart", [])
            total = cart_total(cart)
            order_id = db.create_order(
                phone=from_number,
                customer_name=state.get("customer_name", ""),
                delivery_type=state.get("delivery_type", "recoger"),
                address=state.get("address", ""),
                items=cart,
                total=total,
                payment_method=state.get("payment_method", "efectivo"),
                payment_status="na",
            )
            db.clear_session(from_number)
            msg.body(
                f"🎉 ¡Pedido #{order_id} confirmado! Total: ${total:.0f}\n\n"
                "Te avisamos por aquí cuando esté listo. ¡Gracias por tu compra en Kuro Sushi! 🍣"
            )
        else:
            msg.body("Escribe *sí* para confirmar tu pedido o *cancelar* para cancelarlo.")
        return str(resp)

    if step == "esperando_comprobante":
        num_media = int(request.form.get("NumMedia", 0) or 0)
        if num_media > 0:
            media_url = request.form.get("MediaUrl0")
            mime_type = request.form.get("MediaContentType0", "image/jpeg")
            image_bytes = download_twilio_media(media_url)

            cart = state.get("cart", [])
            total = cart_total(cart)
            receipt_data = None
            receipt_file = None

            if image_bytes:
                ext = "png" if "png" in mime_type else "jpg"
                receipt_file = f"{from_number.replace(':','_').replace('+','')}_{int(time.time())}.{ext}"
                with open(os.path.join(RECEIPTS_DIR, receipt_file), "wb") as f:
                    f.write(image_bytes)
                receipt_data = ai.extract_receipt_info(image_bytes, mime_type, total)

            order_id = db.create_order(
                phone=from_number,
                customer_name=state.get("customer_name", ""),
                delivery_type=state.get("delivery_type", "recoger"),
                address=state.get("address", ""),
                items=cart,
                total=total,
                payment_method="spei",
                payment_status="pendiente",
                receipt_data=receipt_data,
                receipt_file=receipt_file,
            )
            db.clear_session(from_number)

            if receipt_data and receipt_data.get("legible") and not receipt_data.get("coincide_monto", True):
                aviso = f"\n\n⚠️ El monto que leímos (${receipt_data.get('monto')}) no coincide con el total (${total:.0f}). Nuestro equipo lo revisará."
            else:
                aviso = ""

            msg.body(
                f"📸 ¡Comprobante recibido! Pedido #{order_id} por ${total:.0f}.\n"
                f"Está *pendiente de verificación* — en cuanto confirmemos tu pago te avisamos por aquí.{aviso}"
            )
        else:
            msg.body("Por favor envía la *foto o captura* de tu comprobante de transferencia para confirmar tu pedido. Escribe *cancelar* si prefieres cancelar.")
        return str(resp)

    # fallback
    state = {"step": "categoria", "cart": state.get("cart", [])}
    db.save_session(from_number, state)
    msg.body(get_categories_text())
    return str(resp)


# ---------------------------------------------------------------
# Panel admin (API)
# ---------------------------------------------------------------

def check_auth():
    token = request.headers.get("X-Admin-Token") or request.args.get("token")
    return token == ADMIN_TOKEN


@app.route("/api/orders", methods=["GET"])
def api_orders():
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    status = request.args.get("status")
    orders = db.list_orders(status=status)
    return jsonify(orders)


@app.route("/api/orders/<int:order_id>/status", methods=["POST"])
def api_update_status(order_id):
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    new_status = request.json.get("status")
    db.update_order_status(order_id, new_status)
    return jsonify({"ok": True})


@app.route("/api/menu", methods=["GET"])
def api_menu():
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    result = {}
    for cid, cat in menu_data.MENU.items():
        result[cid] = {
            "nombre": cat["nombre"],
            "items": [effective_item(it) for it in cat["items"]],
        }
    return jsonify(result)


@app.route("/api/menu/<item_id>", methods=["POST"])
def api_update_menu(item_id):
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    data = request.json or {}
    db.set_override(item_id, precio=data.get("precio"), activo=data.get("activo"))
    return jsonify({"ok": True})


def send_whatsapp_message(to_phone, body_text):
    """Envía un mensaje saliente de WhatsApp al cliente (requiere credenciales Twilio completas)."""
    from_number = os.environ.get("TWILIO_WHATSAPP_FROM")  # ej. 'whatsapp:+14155238886'
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and from_number):
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(from_=from_number, to=to_phone, body=body_text)
        return True
    except Exception:
        return False


@app.route("/api/orders/<int:order_id>/verify-payment", methods=["POST"])
def api_verify_payment(order_id):
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    data = request.json or {}
    action = data.get("action")  # 'verificar' o 'rechazar'
    orders = [o for o in db.list_orders(limit=1000) if o["id"] == order_id]
    if not orders:
        return jsonify({"error": "pedido no encontrado"}), 404
    order = orders[0]

    if action == "verificar":
        db.update_payment_status(order_id, "verificado", new_order_status="preparando")
        send_whatsapp_message(
            order["phone"],
            f"✅ Confirmamos tu pago del pedido #{order_id}. ¡Ya lo estamos preparando! 🍣"
        )
    elif action == "rechazar":
        db.update_payment_status(order_id, "rechazado", new_order_status="pago_rechazado")
        send_whatsapp_message(
            order["phone"],
            f"⚠️ No pudimos validar el pago de tu pedido #{order_id}. Por favor contáctanos para resolverlo."
        )
    else:
        return jsonify({"error": "acción inválida"}), 400

    return jsonify({"ok": True})


@app.route("/receipts/<path:filename>", methods=["GET"])
def get_receipt(filename):
    if not check_auth():
        return jsonify({"error": "no autorizado"}), 401
    return send_from_directory(RECEIPTS_DIR, filename)


@app.route("/admin", methods=["GET"])
def admin_page():
    return send_from_directory("templates", "admin.html")


@app.route("/", methods=["GET"])
def health():
    return "Kuro Sushi bot activo 🍣"


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
