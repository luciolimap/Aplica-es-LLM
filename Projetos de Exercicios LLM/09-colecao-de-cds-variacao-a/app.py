from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/colecao_cds_variacao.db")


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
            CREATE TABLE IF NOT EXISTS musicians (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                kind TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS cds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                release_year INTEGER NOT NULL,
                is_compilation INTEGER NOT NULL,
                is_double INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS cd_musicians (
                cd_id INTEGER NOT NULL,
                musician_id INTEGER NOT NULL,
                PRIMARY KEY (cd_id, musician_id)
            );
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cd_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                duration TEXT NOT NULL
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
    st.header("Colecao de CDs - Variacao A")
    tab1, tab2, tab3, tab4 = st.tabs(["Musicos", "CDs", "Faixas", "Relatorios"])

    with get_connection() as conn:
        musicians = [dict(row) for row in conn.execute("SELECT * FROM musicians ORDER BY name")]
        cds = [dict(row) for row in conn.execute("SELECT * FROM cds ORDER BY title")]

    with tab1:
        with st.form("musician_form", clear_on_submit=True):
            name = st.text_input("Nome do musico")
            kind = st.selectbox("Tipo", ["Cantor", "Conjunto"])
            save = st.form_submit_button("Cadastrar musico", use_container_width=True)
        if save and name.strip():
            with get_connection() as conn:
                conn.execute("INSERT OR IGNORE INTO musicians (name, kind) VALUES (?, ?)", (name.strip(), kind))
                conn.commit()
            st.rerun()

    with tab2:
        with st.form("cd_form", clear_on_submit=True):
            title = st.text_input("Titulo")
            release_year = st.number_input("Ano", min_value=1900, max_value=2100, step=1)
            selected_musicians = st.multiselect("Musicos relacionados", musicians, format_func=lambda x: x["name"])
            is_compilation = st.checkbox("E coletanea?")
            is_double = st.checkbox("E duplo?")
            save_cd = st.form_submit_button("Cadastrar CD", use_container_width=True)
        if save_cd and title.strip():
            with get_connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO cds (title, release_year, is_compilation, is_double) VALUES (?, ?, ?, ?)",
                    (title.strip(), int(release_year), int(is_compilation), int(is_double)),
                )
                cd_id = cursor.lastrowid
                for musician in selected_musicians:
                    conn.execute("INSERT OR IGNORE INTO cd_musicians (cd_id, musician_id) VALUES (?, ?)", (cd_id, musician["id"]))
                conn.commit()
            st.rerun()

    with tab3:
        if cds:
            with st.form("track_form", clear_on_submit=True):
                cd = st.selectbox("CD", cds, format_func=lambda x: x["title"])
                title = st.text_input("Nome da musica")
                duration = st.text_input("Duracao da faixa", placeholder="03:45")
                save_track = st.form_submit_button("Cadastrar musica", use_container_width=True)
            if save_track and title.strip():
                with get_connection() as conn:
                    conn.execute("INSERT INTO tracks (cd_id, title, duration) VALUES (?, ?, ?)", (cd["id"], title.strip(), duration.strip()))
                    conn.commit()
                st.rerun()
        else:
            st.info("Cadastre um CD antes de incluir faixas.")

    with tab4:
        if musicians:
            musician = st.selectbox("Relatorio por musico", musicians, format_func=lambda x: x["name"])
            with get_connection() as conn:
                by_musician = [dict(row) for row in conn.execute(
                    """
                    SELECT c.title AS cd, c.release_year AS ano, c.is_compilation AS coletanea, c.is_double AS duplo
                    FROM cds c
                    JOIN cd_musicians cm ON cm.cd_id = c.id
                    WHERE cm.musician_id = ?
                    ORDER BY c.title
                    """,
                    (musician["id"],),
                )]
            if by_musician:
                st.dataframe(pd.DataFrame(by_musician), use_container_width=True, hide_index=True)
            else:
                st.info("Nenhum CD encontrado para este musico.")

        track_name = st.text_input("Consultar em quais CDs esta uma musica")
        if track_name.strip():
            with get_connection() as conn:
                by_track = [dict(row) for row in conn.execute(
                    """
                    SELECT t.title AS musica, c.title AS cd, c.release_year AS ano
                    FROM tracks t
                    JOIN cds c ON c.id = t.cd_id
                    WHERE lower(t.title) LIKE lower(?)
                    ORDER BY c.title
                    """,
                    (f"%{track_name.strip()}%",),
                )]
            if by_track:
                st.dataframe(pd.DataFrame(by_track), use_container_width=True, hide_index=True)
            else:
                st.info("Nenhum resultado encontrado.")


def main() -> None:
    st.set_page_config(page_title="Colecao de CDs Variacao A", layout="wide")
    init_db()
    st.title("09 - Exercicio: Colecao de CDs (Variacao A)")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
