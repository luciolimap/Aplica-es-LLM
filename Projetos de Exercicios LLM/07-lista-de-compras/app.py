from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/lista_compras.db")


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
            CREATE TABLE IF NOT EXISTS shopping_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                unit TEXT NOT NULL,
                month_quantity REAL NOT NULL,
                purchase_quantity REAL NOT NULL,
                estimated_price REAL NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"] == 0:
            conn.execute(
                "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
                ("admin", "Administrador", hash_password("admin123")),
            )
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
    st.header("Lista de Compras")
    with st.form("item_form", clear_on_submit=True):
        product_name = st.text_input("Produto")
        unit = st.text_input("Unidade de compra", value="Kg")
        month_quantity = st.number_input("Quantidade prevista no mes", min_value=0.0, step=0.5)
        purchase_quantity = st.number_input("Quantidade efetiva de compra", min_value=0.0, step=0.5)
        estimated_price = st.number_input("Preco estimado", min_value=0.0, step=0.01)
        save = st.form_submit_button("Cadastrar produto", use_container_width=True)
    if save and product_name.strip():
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO shopping_items
                (product_name, unit, month_quantity, purchase_quantity, estimated_price)
                VALUES (?, ?, ?, ?, ?)
                """,
                (product_name.strip(), unit.strip(), month_quantity, purchase_quantity, estimated_price),
            )
            conn.commit()
        st.success("Produto salvo.")

    with get_connection() as conn:
        items = [dict(row) for row in conn.execute("SELECT * FROM shopping_items ORDER BY product_name")]

    if items:
        selected = st.selectbox("Atualizar preco estimado", items, format_func=lambda x: x["product_name"])
        new_price = st.number_input("Novo preco", min_value=0.0, step=0.01)
        if st.button("Aplicar novo preco", use_container_width=True):
            with get_connection() as conn:
                conn.execute("UPDATE shopping_items SET estimated_price = ? WHERE id = ?", (new_price, selected["id"]))
                conn.commit()
            st.rerun()
        frame = pd.DataFrame(items)
        frame["total_item"] = frame["purchase_quantity"] * frame["estimated_price"]
        st.metric("Valor total da lista", f"R$ {frame['total_item'].sum():.2f}")
        st.dataframe(frame, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum item cadastrado.")


def main() -> None:
    st.set_page_config(page_title="Lista de Compras", layout="wide")
    init_db()
    st.title("07 - Exercicio: Lista de Compras")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
