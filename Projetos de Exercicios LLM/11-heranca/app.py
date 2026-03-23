from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path("data/heranca.db")


@dataclass
class PessoaBase:
    code: str
    name: str
    birth_date: date
    address: str
    phones: str

    def obter_idade(self) -> int:
        today = date.today()
        return today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )


@dataclass
class Funcionario(PessoaBase):
    role: str
    salary: float
    admission_date: date

    def reajustar_salario(self, percentual: float) -> float:
        self.salary = round(self.salary * (1 + percentual / 100), 2)
        return self.salary

    def promover(self, novo_cargo: str) -> str:
        self.role = novo_cargo
        return self.role


@dataclass
class Cliente(PessoaBase):
    profession: str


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
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                birth_date TEXT NOT NULL,
                address TEXT NOT NULL,
                phones TEXT NOT NULL,
                role TEXT NOT NULL,
                salary REAL NOT NULL,
                admission_date TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                birth_date TEXT NOT NULL,
                address TEXT NOT NULL,
                phones TEXT NOT NULL,
                profession TEXT NOT NULL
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
    st.header("Heranca")
    st.caption("A superclasse PessoaBase concentra os atributos comuns entre funcionario e cliente.")
    tabs = st.tabs(["Funcionarios", "Clientes", "Consultas"])

    with tabs[0]:
        with st.form("employee_form", clear_on_submit=True):
            code = st.text_input("Matricula")
            name = st.text_input("Nome")
            birth_date = st.date_input("Nascimento", key="emp_birth")
            address = st.text_input("Endereco")
            phones = st.text_input("Telefones")
            role = st.text_input("Cargo")
            salary = st.number_input("Salario", min_value=0.0, step=0.01)
            admission_date = st.date_input("Data de admissao")
            save = st.form_submit_button("Cadastrar funcionario", use_container_width=True)
        if save and code.strip():
            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO employees
                    (code, name, birth_date, address, phones, role, salary, admission_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code.strip(), name.strip(), birth_date.isoformat(), address.strip(), phones.strip(), role.strip(), salary, admission_date.isoformat()),
                )
                conn.commit()
            st.rerun()

    with tabs[1]:
        with st.form("client_form", clear_on_submit=True):
            code = st.text_input("Codigo")
            name = st.text_input("Nome", key="client_name")
            birth_date = st.date_input("Nascimento", key="client_birth")
            address = st.text_input("Endereco", key="client_address")
            phones = st.text_input("Telefones", key="client_phones")
            profession = st.text_input("Profissao")
            save = st.form_submit_button("Cadastrar cliente", use_container_width=True)
        if save and code.strip():
            with get_connection() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO clients (code, name, birth_date, address, phones, profession) VALUES (?, ?, ?, ?, ?, ?)",
                    (code.strip(), name.strip(), birth_date.isoformat(), address.strip(), phones.strip(), profession.strip()),
                )
                conn.commit()
            st.rerun()

    with tabs[2]:
        with get_connection() as conn:
            employees = [dict(row) for row in conn.execute("SELECT * FROM employees ORDER BY name")]
            clients = [dict(row) for row in conn.execute("SELECT * FROM clients ORDER BY name")]

        if employees:
            employee = st.selectbox("Funcionario", employees, format_func=lambda x: x["name"])
            funcionario = Funcionario(
                employee["code"],
                employee["name"],
                date.fromisoformat(employee["birth_date"]),
                employee["address"],
                employee["phones"],
                employee["role"],
                employee["salary"],
                date.fromisoformat(employee["admission_date"]),
            )
            st.write(f"Idade do funcionario: {funcionario.obter_idade()} anos")
            percentual = st.number_input("Percentual de reajuste", min_value=0.0, step=1.0)
            novo_cargo = st.text_input("Novo cargo")
            c1, c2 = st.columns(2)
            if c1.button("Reajustar salario", use_container_width=True):
                novo_salario = funcionario.reajustar_salario(percentual)
                with get_connection() as conn:
                    conn.execute("UPDATE employees SET salary = ? WHERE id = ?", (novo_salario, employee["id"]))
                    conn.commit()
                st.rerun()
            if c2.button("Promover funcionario", use_container_width=True) and novo_cargo.strip():
                cargo = funcionario.promover(novo_cargo.strip())
                with get_connection() as conn:
                    conn.execute("UPDATE employees SET role = ? WHERE id = ?", (cargo, employee["id"]))
                    conn.commit()
                st.rerun()
            st.dataframe(pd.DataFrame(employees), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum funcionario cadastrado.")

        if clients:
            client = st.selectbox("Cliente", clients, format_func=lambda x: x["name"])
            cliente = Cliente(
                client["code"],
                client["name"],
                date.fromisoformat(client["birth_date"]),
                client["address"],
                client["phones"],
                client["profession"],
            )
            st.write(f"Idade do cliente: {cliente.obter_idade()} anos")
            st.dataframe(pd.DataFrame(clients), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum cliente cadastrado.")


def main() -> None:
    st.set_page_config(page_title="Heranca", layout="wide")
    init_db()
    st.title("11 - Exercicio: Heranca")
    if login():
        if st.sidebar.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_app()


if __name__ == "__main__":
    main()
