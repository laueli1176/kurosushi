# -*- coding: utf-8 -*-
import sqlite3
import json
import os
import time

DB_PATH = os.environ.get("DB_PATH", "kuro_sushi.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            phone TEXT PRIMARY KEY,
            state TEXT,
            updated_at REAL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT,
            customer_name TEXT,
            delivery_type TEXT,
            address TEXT,
            items_json TEXT,
            total REAL,
            status TEXT DEFAULT 'recibido',
            payment_method TEXT DEFAULT 'efectivo',
            payment_status TEXT DEFAULT 'na',
            receipt_json TEXT,
            receipt_file TEXT,
            created_at REAL
        )
    """)
    # Migración suave para bases de datos creadas antes de agregar pagos
    existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
    for col, ddl in [
        ("payment_method", "ALTER TABLE orders ADD COLUMN payment_method TEXT DEFAULT 'efectivo'"),
        ("payment_status", "ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'na'"),
        ("receipt_json", "ALTER TABLE orders ADD COLUMN receipt_json TEXT"),
        ("receipt_file", "ALTER TABLE orders ADD COLUMN receipt_file TEXT"),
    ]:
        if col not in existing_cols:
            conn.execute(ddl)
    c.execute("""
        CREATE TABLE IF NOT EXISTS menu_overrides (
            item_id TEXT PRIMARY KEY,
            precio REAL,
            activo INTEGER DEFAULT 1
        )
    """)
    conn.commit()
    conn.close()


# ---------- Sessions (estado de conversación por número) ----------

def get_session(phone):
    conn = get_conn()
    row = conn.execute("SELECT state FROM sessions WHERE phone = ?", (phone,)).fetchone()
    conn.close()
    if row:
        return json.loads(row["state"])
    return None


def save_session(phone, state):
    conn = get_conn()
    conn.execute(
        "INSERT INTO sessions (phone, state, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(phone) DO UPDATE SET state = excluded.state, updated_at = excluded.updated_at",
        (phone, json.dumps(state), time.time()),
    )
    conn.commit()
    conn.close()


def clear_session(phone):
    conn = get_conn()
    conn.execute("DELETE FROM sessions WHERE phone = ?", (phone,))
    conn.commit()
    conn.close()


# ---------- Orders ----------

def create_order(phone, customer_name, delivery_type, address, items, total,
                  payment_method="efectivo", payment_status="na",
                  receipt_data=None, receipt_file=None):
    status = "pago_pendiente" if payment_method == "spei" else "recibido"
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO orders (phone, customer_name, delivery_type, address, items_json, total, status, "
        "payment_method, payment_status, receipt_json, receipt_file, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (phone, customer_name, delivery_type, address, json.dumps(items), total, status,
         payment_method, payment_status,
         json.dumps(receipt_data) if receipt_data else None, receipt_file, time.time()),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()
    return order_id


def update_payment_status(order_id, payment_status, new_order_status=None):
    conn = get_conn()
    if new_order_status:
        conn.execute(
            "UPDATE orders SET payment_status = ?, status = ? WHERE id = ?",
            (payment_status, new_order_status, order_id),
        )
    else:
        conn.execute("UPDATE orders SET payment_status = ? WHERE id = ?", (payment_status, order_id))
    conn.commit()
    conn.close()


def list_orders(status=None, limit=100):
    conn = get_conn()
    if status:
        rows = conn.execute(
            "SELECT * FROM orders WHERE status = ? ORDER BY created_at DESC LIMIT ?",
            (status, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["items"] = json.loads(d["items_json"])
        del d["items_json"]
        d["receipt"] = json.loads(d["receipt_json"]) if d.get("receipt_json") else None
        del d["receipt_json"]
        result.append(d)
    return result


def update_order_status(order_id, status):
    conn = get_conn()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()


# ---------- Menu overrides (para el panel admin) ----------

def get_overrides():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM menu_overrides").fetchall()
    conn.close()
    return {r["item_id"]: {"precio": r["precio"], "activo": bool(r["activo"])} for r in rows}


def set_override(item_id, precio=None, activo=None):
    conn = get_conn()
    existing = conn.execute(
        "SELECT * FROM menu_overrides WHERE item_id = ?", (item_id,)
    ).fetchone()
    if existing:
        new_precio = precio if precio is not None else existing["precio"]
        new_activo = int(activo) if activo is not None else existing["activo"]
        conn.execute(
            "UPDATE menu_overrides SET precio = ?, activo = ? WHERE item_id = ?",
            (new_precio, new_activo, item_id),
        )
    else:
        conn.execute(
            "INSERT INTO menu_overrides (item_id, precio, activo) VALUES (?, ?, ?)",
            (item_id, precio, 1 if activo is None else int(activo)),
        )
    conn.commit()
    conn.close()
