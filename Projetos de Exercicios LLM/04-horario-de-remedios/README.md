# 04 - Horario de Remedios

Aplicacao Streamlit para organizar horarios de medicacao com foco em uso leve em smartphone.

## Funcionalidades
- Cadastrar remedio
- Sugerir horarios de medicacao
- Gerar planilha de horarios
- Visualizar a planilha do dia
- Reorganizar horarios em caso de atraso

## Como executar

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## Acesso inicial
- Usuario: `admin`
- Senha: `admin123`

## Banco local
- SQLite em `data/remedios.db`
