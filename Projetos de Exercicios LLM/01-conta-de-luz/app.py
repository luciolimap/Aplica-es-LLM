from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/conta_luz.db")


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
            CREATE TABLE IF NOT EXISTS light_bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reading_date TEXT NOT NULL,
                reading_number INTEGER NOT NULL,
                kw_spent REAL NOT NULL,
                amount_due REAL NOT NULL,
                payment_date TEXT NOT NULL,
                average_consumption REAL NOT NULL
            );
            """
        )
        exists = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
        if exists == 0:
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
            st.session_state["user_name"] = user["full_name"]
            st.rerun()
        st.error("Usuario ou senha invalidos.")
    return False


def render_app() -> None:
    st.header("Conta de Luz")
    col1, col2 = st.columns(2)
    with col1:
        with st.form("bill_form", clear_on_submit=True):
            reading_date = st.date_input("Data da leitura")
            reading_number = st.number_input("Numero da leitura", min_value=0, step=1)
            kw_spent = st.number_input("KW gasto", min_value=0.0, step=1.0)
            amount_due = st.number_input("Valor a pagar", min_value=0.0, step=0.01)
            payment_date = st.date_input("Data do pagamento")
            average_consumption = st.number_input("Media de consumo", min_value=0.0, step=0.01)
            save = st.form_submit_button("Salvar conta", use_container_width=True)
        if save:
            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO light_bills
                    (reading_date, reading_number, kw_spent, amount_due, payment_date, average_consumption)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reading_date.isoformat(),
                        int(reading_number),
                        kw_spent,
                        amount_due,
                        payment_date.isoformat(),
                        average_consumption,
                    ),
                )
                conn.commit()
            st.success("Conta salva.")

    with get_connection() as conn:
        bills = [dict(row) for row in conn.execute("SELECT * FROM light_bills ORDER BY reading_date")]
        low = conn.execute(
            "SELECT kw_spent, strftime('%m/%Y', reading_date) AS mes FROM light_bills ORDER BY kw_spent ASC LIMIT 1"
        ).fetchone()
        high = conn.execute(
            "SELECT kw_spent, strftime('%m/%Y', reading_date) AS mes FROM light_bills ORDER BY kw_spent DESC LIMIT 1"
        ).fetchone()

    with col2:
        a, b = st.columns(2)
        a.metric("Menor consumo", f"{low['kw_spent']} KW em {low['mes']}" if low else "-")
        b.metric("Maior consumo", f"{high['kw_spent']} KW em {high['mes']}" if high else "-")

    if bills:
        st.dataframe(pd.DataFrame(bills), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma conta cadastrada.")


def main() -> None:
    st.set_page_config(page_title="Conta de Luz", layout="wide")
    init_db()
    st.title("01 - Exercicio: Conta de Luz")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
