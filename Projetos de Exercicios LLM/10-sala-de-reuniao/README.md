# 10 - Sala de Reuniao

Aplicacao Streamlit para cadastro de funcionarios, salas, reunioes, realocacao e consulta de disponibilidade.

## Funcionalidades
- Cadastrar funcionario
- Cadastrar sala de reuniao
- Alocar reuniao em uma sala
- Realocar reuniao
- Consultar salas disponiveis por data e faixa de horario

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
- SQLite em `data/sala_reuniao.db`
