# Projetos de Exercicios LLM

Colecao com 11 aplicacoes web independentes desenvolvidas em Python e Streamlit.

Cada pasta contem:
- `app.py` com o ponto de entrada da aplicacao
- `requirements.txt` com as dependencias
- `data/` para o banco SQLite local
- `README.md` com instrucoes de uso
- `.gitignore` para publicacao no GitHub

Projetos:
- `01-conta-de-luz`
- `02-classe-texto-saida`
- `03-boneco-em-movimento`
- `04-horario-de-remedios`
- `05-gastos-diarios`
- `06-comanda-eletronica-pdv`
- `07-lista-de-compras`
- `08-colecao-de-cds`
- `09-colecao-de-cds-variacao-a`
- `10-sala-de-reuniao`
- `11-heranca`

Como executar qualquer projeto:

```powershell
cd "nome-da-pasta-do-projeto"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Credenciais padrao:
- Usuario: `admin`
- Senha: `admin123`
