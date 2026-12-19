# -*- coding: utf-8 -*-
"""Хранилище на SQLite. Работает локально и на Amvera (постоянное хранилище /data)."""
import json
import os
import sqlite3
import time

# На Amvera есть смонтированное постоянное хранилище /data; локально — ./data
DATA_DIR = os.environ.get("DATA_DIR") or ("/data" if os.path.isdir("/data") else os.path.join(os.getcwd(), "data"))
DB_PATH = os.path.join(DATA_DIR, "shop.sqlite3")


def _connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id    INTEGER PRIMARY KEY,
                username   TEXT,
                full_name  TEXT,
                joined_at  INTEGER
            );
            CREATE TABLE IF NOT EXISTS orders (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER,
                items      TEXT,           -- JSON: {prod_id: {name, price, qty}}
                total      INTEGER,
                name       TEXT,
                phone      TEXT,
                comment    TEXT,
                status     TEXT DEFAULT 'new',  -- new | done
                paid       INTEGER DEFAULT 0,
                created_at INTEGER
            );
            """
        )


def add_user(user_id, username, full_name):
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name, joined_at) VALUES (?,?,?,?)",
            (user_id, username or "", full_name or "", int(time.time())),
        )


def create_order(user_id, items, total, name, phone, comment):
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO orders (user_id, items, total, name, phone, comment, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (user_id, json.dumps(items, ensure_ascii=False), total, name, phone, comment, int(time.time())),
        )
        return cur.lastrowid


def get_order(order_id):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        return dict(row) if row else None


def set_order_paid(order_id):
    with _connect() as conn:
        conn.execute("UPDATE orders SET paid=1 WHERE id=?", (order_id,))


def set_order_status(order_id, status):
    with _connect() as conn:
        conn.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))


def list_orders(status=None, limit=20):
    with _connect() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM orders WHERE status=? ORDER BY id DESC LIMIT ?", (status, limit)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


def user_orders(user_id, limit=10):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]


def stats():
    with _connect() as conn:
        users = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
        orders = conn.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"]
        new = conn.execute("SELECT COUNT(*) c FROM orders WHERE status='new'").fetchone()["c"]
        revenue = conn.execute("SELECT COALESCE(SUM(total),0) s FROM orders WHERE paid=1").fetchone()["s"]
        return {"users": users, "orders": orders, "new_orders": new, "revenue": revenue}


def all_user_ids():
    with _connect() as conn:
        return [r["user_id"] for r in conn.execute("SELECT user_id FROM users").fetchall()]
