from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import streamlit as st

DB_PATH = Path("data/texto_saida.db")


class TextoSaida:
    def __init__(self, texto: str, tamanho: int, cor_fonte: str, cor_fundo: str, componente: str):
        self.texto = texto
        self.tamanho = tamanho
        self.cor_fonte = cor_fonte
        self.cor_fundo = cor_fundo
        self.componente = componente

    def render_html(self) -> str:
        return (
            f"<div style='font-size:{self.tamanho}px;color:{self.cor_fonte};"
            f"background:{self.cor_fundo};padding:1rem;border-radius:10px;'>"
            f"{self.texto}</div>"
        )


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
    st.header("Classe TextoSaida")
    st.caption("A classe foi modelada sem heranca de uma classe visual.")
    cores = {
        "preto": "#111111",
        "branco": "#FFFFFF",
        "azul": "#2563EB",
        "amarelo": "#FACC15",
        "cinza": "#9CA3AF",
    }
    col1, col2 = st.columns(2)
    with col1:
        texto = st.text_area("Texto", "Exemplo de saida configuravel")
        tamanho = st.slider("Tamanho da letra", 12, 48, 20)
        cor_fonte = st.selectbox("Cor da fonte", list(cores.keys()))
        cor_fundo = st.selectbox("Cor do fundo", list(cores.keys()), index=1)
        componente = st.selectbox("Componente de exibicao", ["Caixa destacada", "Markdown", "Codigo"])
    modelo = TextoSaida(texto, tamanho, cores[cor_fonte], cores[cor_fundo], componente)
    with col2:
        st.subheader("Pre-visualizacao")
        if componente == "Codigo":
            st.code(modelo.texto)
        else:
            st.markdown(modelo.render_html(), unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="Classe TextoSaida", layout="wide")
    init_db()
    st.title("02 - Exercicio: Classe TextoSaida")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
