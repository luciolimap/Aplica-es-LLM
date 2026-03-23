from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/comanda.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, digest_hex = stored.split(":")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120000)
    return hmac.compare_digest(digest.hex(), digest_hex)


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                unit_price REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS comandas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'aberta'
            );
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comanda_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (comanda_id) REFERENCES comandas (id),
                FOREIGN KEY (product_id) REFERENCES products (id)
            );
            """
        )
        if conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"] == 0:
            conn.execute(
                "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
                ("admin", "Administrador", hash_password("admin123")),
            )
        produtos = [("Pao Frances", 1.20), ("Leite", 6.50), ("Cafe", 18.90)]
        for name, price in produtos:
            conn.execute("INSERT OR IGNORE INTO products (name, unit_price) VALUES (?, ?)", (name, price))
        conn.commit()


def login() -> bool:
    if st.session_state.get("authenticated"):
        return True
    st.info("Use admin / admin123 no primeiro acesso.")
    with st.form("login"):
        username = st.text_input("Usuario")
        password = st.text_input("Senha", type="password")
        submitted = st.form_submit_button("Entrar", use_container_width=True)
    if submitted:
        with get_connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
        if user and verify_password(password, user["password_hash"]):
            st.session_state["authenticated"] = True
            st.rerun()
        st.error("Usuario ou senha invalidos.")
    return False


def render_app() -> None:
    st.header("Comanda Eletronica (PDV)")
    with get_connection() as conn:
        products = [dict(row) for row in conn.execute("SELECT * FROM products ORDER BY name")]
        comandas = [dict(row) for row in conn.execute("SELECT * FROM comandas ORDER BY id DESC")]

    c1, c2 = st.columns(2)
    with c1:
        with st.form("comanda_form", clear_on_submit=True):
            code = st.text_input("Numero da comanda")
            open_comanda = st.form_submit_button("Abrir comanda", use_container_width=True)
        if open_comanda and code.strip():
            with get_connection() as conn:
                conn.execute("INSERT OR IGNORE INTO comandas (code) VALUES (?)", (code.strip(),))
                conn.commit()
            st.rerun()

    abertas = [item for item in comandas if item["status"] == "aberta"]
    if abertas:
        with c2:
            with st.form("item_form", clear_on_submit=True):
                comanda = st.selectbox("Comanda", abertas, format_func=lambda x: x["code"])
                product = st.selectbox("Produto", products, format_func=lambda x: f"{x['name']} - R$ {x['unit_price']:.2f}")
                quantity = st.number_input("Quantidade", min_value=1.0, step=1.0)
                add_item = st.form_submit_button("Registrar produto", use_container_width=True)
            if add_item:
                with get_connection() as conn:
                    conn.execute(
                        "INSERT INTO items (comanda_id, product_id, quantity) VALUES (?, ?, ?)",
                        (comanda["id"], product["id"], quantity),
                    )
                    conn.commit()
                st.success("Item registrado.")

        selected = st.selectbox("Ler dados da comanda", abertas, format_func=lambda x: x["code"], key="read")
        with get_connection() as conn:
            itens = [dict(row) for row in conn.execute(
                """
                SELECT p.name AS produto, i.quantity AS quantidade, p.unit_price AS valor_unitario,
                       ROUND(i.quantity * p.unit_price, 2) AS subtotal
                FROM items i
                JOIN products p ON p.id = i.product_id
                WHERE i.comanda_id = ?
                """,
                (selected["id"],),
            )]
        total = sum(item["subtotal"] for item in itens)
        st.metric("Valor total da compra", f"R$ {total:.2f}")
        if itens:
            st.dataframe(pd.DataFrame(itens), use_container_width=True, hide_index=True)
        else:
            st.info("A comanda ainda nao possui itens.")
        if st.button("Finalizar compra", use_container_width=True):
            with get_connection() as conn:
                conn.execute("UPDATE comandas SET status = 'finalizada' WHERE id = ?", (selected["id"],))
                conn.commit()
            st.rerun()
    else:
        st.info("Nenhuma comanda aberta.")


def main() -> None:
    st.set_page_config(page_title="Comanda Eletronica", layout="wide")
    init_db()
    st.title("06 - Exercicio: Comanda Eletronica (PDV)")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
