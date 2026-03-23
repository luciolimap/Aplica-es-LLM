# Aplicacoes LLM

Colecao de 11 aplicacoes web desenvolvidas em **Python + Streamlit**, organizadas como projetos independentes para estudo, demonstracao e publicacao no GitHub.

## Visao Geral

Este repositorio reune exercicios transformados em apps web com:
- interface em Streamlit
- persistencia local com SQLite quando necessario
- autenticacao local com senha protegida por hash
- estrutura separada por projeto, facilitando manutencao e publicacao

Todos os projetos estao centralizados em:

[`Projetos de Exercicios LLM`](./Projetos%20de%20Exercicios%20LLM/)

## Estrutura

Cada aplicacao possui sua propria pasta com:
- `app.py`
- `requirements.txt`
- `README.md`
- `.gitignore`
- `data/` para o banco local

## Aplicacoes

| # | Projeto | Descricao |
|---|---|---|
| 01 | `conta-de-luz` | Cadastro de contas e consulta de menor e maior consumo |
| 02 | `classe-texto-saida` | Configuracao visual de texto sem heranca de classe visual |
| 03 | `boneco-em-movimento` | Cadastro, movimentacao e alteracao de direcao de bonecos |
| 04 | `horario-de-remedios` | Planejamento diario de medicacao com reorganizacao de horarios |
| 05 | `gastos-diarios` | Controle de gastos, tipos e relatorio consolidado |
| 06 | `comanda-eletronica-pdv` | Registro de consumo, leitura de comanda e fechamento de compra |
| 07 | `lista-de-compras` | Cadastro de itens e calculo do valor total estimado |
| 08 | `colecao-de-cds` | Cadastro simples e consulta de colecao de CDs |
| 09 | `colecao-de-cds-variacao-a` | Controle de musicos, CDs, faixas e relatorios |
| 10 | `sala-de-reuniao` | Cadastro de salas, reunioes, realocacao e disponibilidade |
| 11 | `heranca` | Demonstracao de superclasse comum entre cliente e funcionario |

## Como Executar

Escolha uma das pastas dentro de `Projetos de Exercicios LLM` e rode:

```powershell
cd "Projetos de Exercicios LLM\nome-do-projeto"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## Acesso Inicial

As aplicacoes usam, por padrao:
- Usuario: `admin`
- Senha: `admin123`

## Organizacao do Repositorio

Este repositorio foi estruturado para permitir dois caminhos:
- manter tudo como uma colecao unica de projetos
- separar qualquer pasta como repositorio independente no futuro

## Conteudo Principal

- [Colecao de projetos](./Projetos%20de%20Exercicios%20LLM/README.md)
- [01 - Conta de Luz](./Projetos%20de%20Exercicios%20LLM/01-conta-de-luz/README.md)
- [02 - Classe TextoSaida](./Projetos%20de%20Exercicios%20LLM/02-classe-texto-saida/README.md)
- [03 - Boneco em Movimento](./Projetos%20de%20Exercicios%20LLM/03-boneco-em-movimento/README.md)
- [04 - Horario de Remedios](./Projetos%20de%20Exercicios%20LLM/04-horario-de-remedios/README.md)
- [05 - Gastos Diarios](./Projetos%20de%20Exercicios%20LLM/05-gastos-diarios/README.md)
- [06 - Comanda Eletronica](./Projetos%20de%20Exercicios%20LLM/06-comanda-eletronica-pdv/README.md)
- [07 - Lista de Compras](./Projetos%20de%20Exercicios%20LLM/07-lista-de-compras/README.md)
- [08 - Colecao de CDs](./Projetos%20de%20Exercicios%20LLM/08-colecao-de-cds/README.md)
- [09 - Colecao de CDs Variacao A](./Projetos%20de%20Exercicios%20LLM/09-colecao-de-cds-variacao-a/README.md)
- [10 - Sala de Reuniao](./Projetos%20de%20Exercicios%20LLM/10-sala-de-reuniao/README.md)
- [11 - Heranca](./Projetos%20de%20Exercicios%20LLM/11-heranca/README.md)
