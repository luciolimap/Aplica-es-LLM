from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/gastos.db")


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
            CREATE TABLE IF NOT EXISTS expense_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            );
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expense_type_id INTEGER NOT NULL,
                expense_date TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                description TEXT,
                FOREIGN KEY (expense_type_id) REFERENCES expense_types (id)
            );
            """
        )
        if conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"] == 0:
            conn.execute(
                "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
                ("admin", "Administrador", hash_password("admin123")),
            )
        for item in ["Remedio", "Roupa", "Refeicao"]:
            conn.execute("INSERT OR IGNORE INTO expense_types (name) VALUES (?)", (item,))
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
    st.header("Gastos Diarios")
    with get_connection() as conn:
        types = [dict(row) for row in conn.execute("SELECT * FROM expense_types ORDER BY name")]

    c1, c2 = st.columns(2)
    with c1:
        with st.form("type_form", clear_on_submit=True):
            type_name = st.text_input("Novo tipo de gasto")
            save_type = st.form_submit_button("Salvar tipo", use_container_width=True)
        if save_type and type_name.strip():
            with get_connection() as conn:
                conn.execute("INSERT OR IGNORE INTO expense_types (name) VALUES (?)", (type_name.strip(),))
                conn.commit()
            st.rerun()

    with c2:
        with st.form("expense_form", clear_on_submit=True):
            expense_date = st.date_input("Data do gasto")
            expense_type = st.selectbox("Tipo", types, format_func=lambda x: x["name"])
            amount = st.number_input("Valor", min_value=0.0, step=0.01)
            method = st.selectbox(
                "Forma de pagamento",
                ["Dinheiro", "Cartao de credito", "Cartao de debito", "Ticket Alimentacao", "Refeicao"],
            )
            description = st.text_input("Descricao")
            save_expense = st.form_submit_button("Salvar gasto", use_container_width=True)
        if save_expense:
            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO expenses (expense_type_id, expense_date, amount, payment_method, description)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (expense_type["id"], expense_date.isoformat(), amount, method, description.strip()),
                )
                conn.commit()
            st.success("Gasto registrado.")

    with get_connection() as conn:
        expenses = [dict(row) for row in conn.execute(
            """
            SELECT e.id, t.name AS tipo, e.expense_date AS data, e.amount AS valor,
                   e.payment_method AS forma_pagamento, e.description AS descricao
            FROM expenses e
            JOIN expense_types t ON t.id = e.expense_type_id
            ORDER BY e.expense_date DESC
            """
        )]
        report = [dict(row) for row in conn.execute(
            """
            SELECT t.name AS tipo, e.payment_method AS forma_pagamento, ROUND(SUM(e.amount), 2) AS total
            FROM expenses e
            JOIN expense_types t ON t.id = e.expense_type_id
            GROUP BY t.name, e.payment_method
            ORDER BY t.name, e.payment_method
            """
        )]

    if expenses:
        st.dataframe(pd.DataFrame(expenses), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum gasto cadastrado.")
    st.subheader("Relatorio mensal")
    if report:
        st.dataframe(pd.DataFrame(report), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum relatorio disponivel.")


def main() -> None:
    st.set_page_config(page_title="Gastos Diarios", layout="wide")
    init_db()
    st.title("05 - Exercicio: Gastos Diarios")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
