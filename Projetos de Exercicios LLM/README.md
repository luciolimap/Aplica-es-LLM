# Projetos de Exercicios LLM

Colecao com 11 aplicacoes independentes em **Python + Streamlit**, organizadas para estudo, demonstracao e versionamento no GitHub.

## O que voce encontra aqui

Cada projeto foi isolado em sua propria pasta para facilitar:
- execucao local
- manutencao
- publicacao individual
- reaproveitamento em portfolio

## Estrutura padrao de cada projeto

- `app.py` com a aplicacao Streamlit
- `requirements.txt` com as dependencias
- `README.md` com instrucoes do projeto
- `.gitignore` para publicacao
- `data/` para o banco local SQLite

## Lista de projetos

| # | Pasta | Foco |
|---|---|---|
| 01 | `01-conta-de-luz` | Cadastro de contas e analise de consumo |
| 02 | `02-classe-texto-saida` | Configuracao de texto e exibicao visual |
| 03 | `03-boneco-em-movimento` | Cadastro e movimento de bonecos |
| 04 | `04-horario-de-remedios` | Planejamento diario de medicacao |
| 05 | `05-gastos-diarios` | Controle de gastos pessoais |
| 06 | `06-comanda-eletronica-pdv` | Operacao de comanda e fechamento |
| 07 | `07-lista-de-compras` | Lista mensal com valor total estimado |
| 08 | `08-colecao-de-cds` | Cadastro simples de colecao |
| 09 | `09-colecao-de-cds-variacao-a` | Controle avancado de CDs e musicas |
| 10 | `10-sala-de-reuniao` | Gestao de salas e reunioes |
| 11 | `11-heranca` | Exemplo de heranca com classes de dominio |

## Como executar qualquer projeto

```powershell
cd "nome-da-pasta-do-projeto"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## Credenciais padrao

- Usuario: `admin`
- Senha: `admin123`
