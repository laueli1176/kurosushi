# Kuro Sushi — Bot de WhatsApp + Panel Admin

## Qué incluye
- `bot.py` — servidor Flask: webhook de WhatsApp (Twilio) + API del panel admin
- `menu_data.py` — menú completo (Entradas, Clásicos, Empanizados, Forrados y Especiales, Extras) transcrito de tus imágenes
- `db.py` — base de datos SQLite (pedidos, sesiones de conversación, precios editados desde el panel)
- `templates/admin.html` — panel admin (pedidos en vivo + editor de menú)
- `Procfile`, `requirements.txt` — listos para Railway

## 1. Desplegar en Railway
1. Sube esta carpeta a un repo de GitHub (o usa `railway up` desde la terminal).
2. En Railway: New Project → Deploy from GitHub repo.
3. Railway detecta el `Procfile` automáticamente (usa gunicorn).
4. En **Variables**, agrega:
   - `ADMIN_TOKEN` = una clave que tú elijas (para entrar al panel admin). Por defecto es `kuro2026`, cámbiala.
   - `ANTHROPIC_API_KEY` = tu API key de Claude (console.anthropic.com) — usada para entender pedidos en lenguaje natural y responder preguntas.
   - `GEMINI_API_KEY` = tu API key de Gemini (aistudio.google.com/apikey) — usada para clasificar la intención del mensaje y leer comprobantes SPEI.
   - `TWILIO_ACCOUNT_SID` y `TWILIO_AUTH_TOKEN` = de tu consola de Twilio (necesarias para descargar las fotos de comprobante que llegan por WhatsApp).
   - `TWILIO_WHATSAPP_FROM` = tu número de WhatsApp de Twilio, formato `whatsapp:+14155238886` (para poder avisar automáticamente al cliente cuando verificas su pago).
   - `SPEI_CLABE`, `SPEI_BANCO`, `SPEI_BENEFICIARIO` = tus datos bancarios reales que se le muestran al cliente para transferir.
   - Opcional: `CLAUDE_MODEL` (default `claude-haiku-4-5-20251001`) y `GEMINI_MODEL` (default `gemini-3.5-flash`) por si quieres cambiar de modelo.
5. Railway te da una URL pública, ej: `https://kuro-sushi-production.up.railway.app`

> Si no configuras `ANTHROPIC_API_KEY` / `GEMINI_API_KEY`, el bot sigue funcionando 100% con el flujo de números (categoría → producto → cantidad); la IA es un extra que se activa solo cuando las keys están presentes.

> Los comprobantes de pago se guardan como archivos en la carpeta `receipts/` del contenedor. Igual que la base de datos, para que sobrevivan entre deploys necesitas un **Volume** en Railway montado en esa ruta (variable `RECEIPTS_DIR=/data/receipts`).

> Nota: SQLite guarda el archivo `kuro_sushi.db` en el disco del contenedor. Railway resetea el filesystem en cada deploy nuevo si no usas un volumen. Para producción real, agrega un **Volume** en Railway y monta `/data`, luego pon `DB_PATH=/data/kuro_sushi.db` como variable de entorno.

## 2. Conectar Twilio
1. En [console.twilio.com](https://console.twilio.com) ve a **Messaging → Try it out → Send a WhatsApp message** (o tu WhatsApp Sender ya aprobado si ya tienes el número dedicado).
2. En la configuración del número de WhatsApp, en **"When a message comes in"**, pega:
   `https://TU-URL-DE-RAILWAY.up.railway.app/webhook`
   Método: `HTTP POST`
3. Guarda. Ya puedes escribirle al número de Twilio/WhatsApp y el bot responde.

## 3. Panel Admin
Entra a `https://TU-URL-DE-RAILWAY.up.railway.app/admin`, pon el token (`ADMIN_TOKEN`) y verás:
- **Pedidos en vivo**: se actualizan solos cada 5 segundos, puedes cambiar el estado (recibido → preparando → listo → entregado)
- **Menú y precios**: cambia precio o desactiva cualquier producto sin tocar código

## 4. Flujo del cliente en WhatsApp

**Por número (siempre funciona):**
```
hola → ve categorías
2 → ve productos de Clásicos
2.1 → elige California Roll
2 → cantidad (2 órdenes)
carrito → ver resumen
```

**Por lenguaje natural (con ANTHROPIC_API_KEY + GEMINI_API_KEY configuradas):**
```
"quiero 2 california roll y un filadelfia" → Gemini detecta que quiere agregar productos,
                                              Claude identifica cuáles del catálogo y las cantidades
"¿el kakiage roll tiene camarón?" → Claude responde la pregunta usando el menú real
```

**Pago:**
```
confirmar → elige recoger/domicilio, da nombre
efectivo → paga al recibir, se confirma el pedido directo
transferencia → el bot manda CLABE/banco/monto, el cliente manda foto del comprobante,
                Gemini Vision extrae monto/banco/fecha y el pedido queda "pago_pendiente"
                hasta que TÚ lo verificas en el panel admin (botón "Verificar pago")
```

Al verificar o rechazar un pago desde el panel, el bot le manda automáticamente un mensaje de WhatsApp al cliente avisándole (requiere `TWILIO_WHATSAPP_FROM` configurado).

## Próximos pasos sugeridos
- Agregar notificación automática al cliente cuando cambias el estado a "listo".
- Agregar horario de atención (rechazar pedidos fuera de horario).
- Métricas de ventas del día en el panel admin.
- Guardar el histórico de conversación para que Claude tenga más contexto en pedidos de varios mensajes.
