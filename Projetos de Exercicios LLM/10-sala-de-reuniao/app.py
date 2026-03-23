from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/sala_reuniao.db")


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
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                extension_number TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meeting_rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                seats INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                employee_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                meeting_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"] == 0:
            conn.execute(
                "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
                ("admin", "Administrador", hash_password("admin123")),
            )
        for room_name, seats in [("Sala 101", 8), ("Sala 105", 12), ("Sala 201", 20)]:
            conn.execute("INSERT OR IGNORE INTO meeting_rooms (name, seats) VALUES (?, ?)", (room_name, seats))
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
    st.header("Sala de Reuniao")
    tabs = st.tabs(["Cadastros", "Reunioes", "Disponibilidade"])
    with get_connection() as conn:
        employees = [dict(row) for row in conn.execute("SELECT * FROM employees ORDER BY name")]
        rooms = [dict(row) for row in conn.execute("SELECT * FROM meeting_rooms ORDER BY name")]

    with tabs[0]:
        c1, c2 = st.columns(2)
        with c1:
            with st.form("employee_form", clear_on_submit=True):
                name = st.text_input("Funcionario")
                role = st.text_input("Cargo")
                extension = st.text_input("Ramal")
                save_employee = st.form_submit_button("Cadastrar funcionario", use_container_width=True)
            if save_employee and name.strip():
                with get_connection() as conn:
                    conn.execute("INSERT INTO employees (name, role, extension_number) VALUES (?, ?, ?)", (name.strip(), role.strip(), extension.strip()))
                    conn.commit()
                st.rerun()
        with c2:
            with st.form("room_form", clear_on_submit=True):
                room_name = st.text_input("Sala")
                seats = st.number_input("Numero de lugares", min_value=1, step=1)
                save_room = st.form_submit_button("Cadastrar sala", use_container_width=True)
            if save_room and room_name.strip():
                with get_connection() as conn:
                    conn.execute("INSERT OR IGNORE INTO meeting_rooms (name, seats) VALUES (?, ?)", (room_name.strip(), int(seats)))
                    conn.commit()
                st.rerun()

    with tabs[1]:
        if employees and rooms:
            with st.form("meeting_form", clear_on_submit=True):
                room = st.selectbox("Sala", rooms, format_func=lambda x: f"{x['name']} ({x['seats']} lugares)")
                employee = st.selectbox("Responsavel", employees, format_func=lambda x: x["name"])
                meeting_date = st.date_input("Data")
                start_time = st.time_input("Horario inicial")
                end_time = st.time_input("Horario final")
                subject = st.text_input("Assunto")
                save_meeting = st.form_submit_button("Alocar reuniao", use_container_width=True)
            if save_meeting:
                with get_connection() as conn:
                    conn.execute(
                        "INSERT INTO meetings (room_id, employee_id, subject, meeting_date, start_time, end_time) VALUES (?, ?, ?, ?, ?, ?)",
                        (room["id"], employee["id"], subject.strip(), meeting_date.isoformat(), start_time.strftime("%H:%M"), end_time.strftime("%H:%M")),
                    )
                    conn.commit()
                st.rerun()
        meetings = [dict(row) for row in get_connection().execute(
            """
            SELECT m.id, r.name AS sala, e.name AS funcionario, e.extension_number AS ramal,
                   m.subject AS assunto, m.meeting_date AS data, m.start_time AS inicio, m.end_time AS fim
            FROM meetings m
            JOIN meeting_rooms r ON r.id = m.room_id
            JOIN employees e ON e.id = m.employee_id
            ORDER BY m.meeting_date DESC, m.start_time
            """
        )]
        if meetings:
            st.dataframe(pd.DataFrame(meetings), use_container_width=True, hide_index=True)
            chosen = st.selectbox("Realocar reuniao", meetings, format_func=lambda x: f"{x['assunto']} - {x['data']} {x['inicio']}")
            new_room = st.selectbox("Nova sala", rooms, format_func=lambda x: x["name"])
            new_date = st.date_input("Nova data")
            new_start = st.time_input("Novo inicio")
            new_end = st.time_input("Novo fim")
            if st.button("Aplicar realocacao", use_container_width=True):
                with get_connection() as conn:
                    conn.execute(
                        "UPDATE meetings SET room_id = ?, meeting_date = ?, start_time = ?, end_time = ? WHERE id = ?",
                        (new_room["id"], new_date.isoformat(), new_start.strftime("%H:%M"), new_end.strftime("%H:%M"), chosen["id"]),
                    )
                    conn.commit()
                st.rerun()
        else:
            st.info("Nenhuma reuniao cadastrada.")

    with tabs[2]:
        query_date = st.date_input("Consultar data")
        start_range = st.time_input("Faixa inicial")
        end_range = st.time_input("Faixa final")
        with get_connection() as conn:
            available = [dict(row) for row in conn.execute(
                """
                SELECT r.name AS sala, r.seats AS lugares
                FROM meeting_rooms r
                WHERE r.id NOT IN (
                    SELECT room_id
                    FROM meetings
                    WHERE meeting_date = ?
                      AND NOT (end_time <= ? OR start_time >= ?)
                )
                ORDER BY r.name
                """,
                (query_date.isoformat(), start_range.strftime("%H:%M"), end_range.strftime("%H:%M")),
            )]
        if available:
            st.dataframe(pd.DataFrame(available), use_container_width=True, hide_index=True)
        else:
            st.warning("Nenhuma sala disponivel para a faixa consultada.")


def main() -> None:
    st.set_page_config(page_title="Sala de Reuniao", layout="wide")
    init_db()
    st.title("10 - Exercicio: Sala de Reuniao")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
