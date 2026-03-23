from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/boneco.db")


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
            CREATE TABLE IF NOT EXISTS dolls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                x INTEGER NOT NULL,
                y INTEGER NOT NULL,
                direction TEXT NOT NULL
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
            st.rerun()
        st.error("Usuario ou senha invalidos.")
    return False


def render_app() -> None:
    st.header("Boneco em Movimento")
    direcoes = ["cima", "baixo", "esquerda", "direita"]
    with st.form("cadastro", clear_on_submit=True):
        name = st.text_input("Nome do boneco")
        x = st.number_input("Coordenada X", step=1)
        y = st.number_input("Coordenada Y", step=1)
        direction = st.selectbox("Direcao", direcoes)
        save = st.form_submit_button("Cadastrar", use_container_width=True)
    if save and name.strip():
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO dolls (name, x, y, direction) VALUES (?, ?, ?, ?)",
                (name.strip(), int(x), int(y), direction),
            )
            conn.commit()
        st.success("Boneco cadastrado.")

    with get_connection() as conn:
        dolls = [dict(row) for row in conn.execute("SELECT * FROM dolls ORDER BY name")]

    if dolls:
        options = {f"{row['name']} (#{row['id']})": row for row in dolls}
        selected = options[st.selectbox("Selecione um boneco", list(options.keys()))]
        c1, c2 = st.columns(2)
        if c1.button("Mover 1 unidade", use_container_width=True):
            delta = {"cima": (0, 1), "baixo": (0, -1), "esquerda": (-1, 0), "direita": (1, 0)}
            dx, dy = delta[selected["direction"]]
            with get_connection() as conn:
                conn.execute("UPDATE dolls SET x = x + ?, y = y + ? WHERE id = ?", (dx, dy, selected["id"]))
                conn.commit()
            st.rerun()
        new_direction = c2.selectbox("Nova direcao", direcoes)
        if c2.button("Alterar direcao", use_container_width=True):
            with get_connection() as conn:
                conn.execute("UPDATE dolls SET direction = ? WHERE id = ?", (new_direction, selected["id"]))
                conn.commit()
            st.rerun()

    if dolls:
        st.dataframe(pd.DataFrame(dolls), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum boneco cadastrado.")


def main() -> None:
    st.set_page_config(page_title="Boneco em Movimento", layout="wide")
    init_db()
    st.title("03 - Exercicio: Boneco em Movimento")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
