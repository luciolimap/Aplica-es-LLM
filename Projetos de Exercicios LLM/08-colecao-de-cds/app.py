from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/colecao_cds.db")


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
            CREATE TABLE IF NOT EXISTS cds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                release_year INTEGER NOT NULL,
                artist_name TEXT NOT NULL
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
    st.header("Colecao de CDs")
    st.caption("Interface simples e leve para dispositivos mais limitados.")
    with st.form("cd_form", clear_on_submit=True):
        title = st.text_input("Titulo do CD")
        release_year = st.number_input("Ano de lancamento", min_value=1900, max_value=2100, step=1)
        artist_name = st.text_input("Cantor ou conjunto")
        save = st.form_submit_button("Cadastrar CD", use_container_width=True)
    if save and title.strip() and artist_name.strip():
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO cds (title, release_year, artist_name) VALUES (?, ?, ?)",
                (title.strip(), int(release_year), artist_name.strip()),
            )
            conn.commit()
        st.success("CD cadastrado.")

    with get_connection() as conn:
        cds = [dict(row) for row in conn.execute("SELECT * FROM cds ORDER BY artist_name, title")]
    if cds:
        st.dataframe(pd.DataFrame(cds), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum CD cadastrado.")


def main() -> None:
    st.set_page_config(page_title="Colecao de CDs", layout="wide")
    init_db()
    st.title("08 - Exercicio: Colecao de CDs")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
