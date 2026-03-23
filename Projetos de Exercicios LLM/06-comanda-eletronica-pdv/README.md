# 06 - Comanda Eletronica (PDV)

Aplicacao Streamlit para registro de produtos consumidos em uma comanda e fechamento da compra.

## Funcionalidades
- Registrar produto na comanda
- Ler dados da comanda
- Calcular valor total da compra
- Finalizar compra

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
- SQLite em `data/comanda.db`
