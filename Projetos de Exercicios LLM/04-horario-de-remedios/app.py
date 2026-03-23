from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/remedios.db")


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
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT NOT NULL,
                medicine_name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                duration_days INTEGER NOT NULL,
                times_per_day INTEGER NOT NULL,
                dosage TEXT NOT NULL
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


def build_schedule(times_per_day: int, target_date: date, delay_minutes: int) -> list[str]:
    interval = max(1, int(24 / max(1, times_per_day)))
    base = datetime.combine(target_date, datetime.min.time()).replace(hour=6)
    return [
        (base + timedelta(hours=interval * idx, minutes=delay_minutes)).strftime("%H:%M")
        for idx in range(times_per_day)
    ]


def render_app() -> None:
    st.header("Horario de Remedios")
    st.caption("Interface compacta para uso confortavel em smartphone.")
    with st.form("cadastro", clear_on_submit=True):
        patient_name = st.text_input("Nome do paciente")
        medicine_name = st.text_input("Nome do remedio")
        start_date = st.date_input("Data de inicio")
        duration_days = st.number_input("Quantidade de dias", min_value=1, step=1)
        times_per_day = st.selectbox("Vezes por dia", [1, 2, 3, 4, 6, 8])
        dosage = st.text_input("Dosagem")
        save = st.form_submit_button("Cadastrar remedio", use_container_width=True)
    if save and patient_name.strip() and medicine_name.strip():
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO medicines (patient_name, medicine_name, start_date, duration_days, times_per_day, dosage)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    patient_name.strip(),
                    medicine_name.strip(),
                    start_date.isoformat(),
                    int(duration_days),
                    int(times_per_day),
                    dosage.strip(),
                ),
            )
            conn.commit()
        st.success("Remedio cadastrado.")

    with get_connection() as conn:
        medicines = [dict(row) for row in conn.execute("SELECT * FROM medicines ORDER BY medicine_name")]

    if medicines:
        options = {f"{m['medicine_name']} - {m['patient_name']}": m for m in medicines}
        chosen = options[st.selectbox("Selecione um cadastro", list(options.keys()))]
        selected_date = st.date_input("Data da planilha", value=date.today())
        delay = st.slider("Atraso para reorganizar horarios (minutos)", 0, 240, 0, 15)
        plan = [
            {
                "paciente": chosen["patient_name"],
                "remedio": chosen["medicine_name"],
                "dosagem": chosen["dosage"],
                "horario": horario,
            }
            for horario in build_schedule(chosen["times_per_day"], selected_date, delay)
        ]
        st.dataframe(pd.DataFrame(plan), use_container_width=True, hide_index=True)
        csv = pd.DataFrame(plan).to_csv(index=False).encode("utf-8")
        st.download_button("Baixar planilha CSV", csv, "planilha_remedios.csv", "text/csv")
    else:
        st.info("Nenhum remedio cadastrado.")


def main() -> None:
    st.set_page_config(page_title="Horario de Remedios", layout="wide")
    init_db()
    st.title("04 - Exercicio: Horario de Remedios")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
