# Ingestão e Busca Semântica com LangChain e Postgres
 
Desafio técnico do **MBA em Engenharia de Software com IA (Full Cycle)**, módulo *Introdução ao LangChain*.
 
O projeto implementa um RAG (Retrieval-Augmented Generation) simples:
 
1. **Ingestão:** lê um arquivo PDF, divide o conteúdo em chunks, gera os embeddings e armazena os vetores no PostgreSQL com a extensão pgVector.
2. **Busca:** um chat via linha de comando (CLI) que responde perguntas **somente com base no conteúdo do PDF**. Perguntas fora do contexto recebem a resposta padrão *"Não tenho informações necessárias para responder sua pergunta."*
 
---
 
## Tecnologias
 
- **Python** 3.11+
- **LangChain** (`langchain`, `langchain-openai`, `langchain-community`, `langchain-postgres`, `langchain-text-splitters`)
- **PostgreSQL 17 + pgVector** (imagem `pgvector/pgvector:pg17`)
- **Docker & Docker Compose**
- **OpenAI** para embeddings e LLM
 
### Modelos utilizados
 
| Finalidade | Modelo |
|---|---|
| Embeddings | `text-embedding-3-small` |
| LLM (respostas) | `gpt-6-luna` |
 
---
 
## Como funciona
 
### Ingestão (`src/ingest.py`)
 
1. Carrega o PDF com `PyPDFLoader`.
2. Divide o texto com `RecursiveCharacterTextSplitter` em chunks de **1000 caracteres** com **overlap de 150**.
3. Remove metadados vazios de cada chunk.
4. Gera os embeddings com `OpenAIEmbeddings` e grava tudo no Postgres com `PGVector`.
 
Cada chunk recebe um ID fixo (`doc-0`, `doc-1`, ...). Por isso, rodar a ingestão de novo **sobrescreve** os registros em vez de duplicá-los.
 
### Busca (`src/search.py`)
 
A função `search_prompt()` monta e devolve uma chain do LangChain que, para cada pergunta:
 
1. Vetoriza a pergunta.
2. Busca os **10 chunks mais relevantes** (`similarity_search_with_score(query, k=10)`).
3. Concatena os trechos encontrados no `CONTEXTO` do prompt.
4. Chama a LLM com as regras do prompt (responder só com base no contexto, sem conhecimento externo nem opiniões).
5. Retorna a resposta em texto.
 
### Chat (`src/chat.py`)
 
Loop interativo no terminal. Lê a pergunta, chama a chain e imprime a resposta. Digite `sair` (ou pressione `Ctrl+C`) para encerrar.
 
---
 
## Estrutura do projeto
 
```
├── docker-compose.yml   # Postgres + pgVector
├── requirements.txt     # Dependências Python
├── .env.example         # Template das variáveis de ambiente
├── src/
│   ├── ingest.py        # Script de ingestão do PDF
│   ├── search.py        # Busca semântica + chamada à LLM
│   └── chat.py          # CLI para interação com o usuário
├── document.pdf         # PDF usado na ingestão
└── README.md
```
 
---
 
## Pré-requisitos
 
- Python 3.11 ou superior
- Docker e Docker Compose
- Uma API Key da OpenAI
 
---
 
## Como executar
 
### 1. Clonar o repositório
 
```bash
git clone https://github.com/wilkersouza/mba-ia-desafio-ingestao-busca.git
cd mba-ia-desafio-ingestao-busca
```
 
### 2. Criar e ativar o ambiente virtual
 
```bash
python3 -m venv venv
```
 
### 3. Instalar as dependências
 
```bash
pip install -r requirements.txt
```
 
### 4. Configurar as variáveis de ambiente
 
```bash
cp .env.example .env
```
 
Preencha o `.env`:
 
```env
OPENAI_API_KEY=sua-chave-aqui
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_LLM_MODEL=gpt-6-luna
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
PG_VECTOR_COLLECTION_NAME=documentos
PDF_PATH=document.pdf
```
 
| Variável | Descrição |
|---|---|
| `OPENAI_API_KEY` | Sua chave da API da OpenAI |
| `OPENAI_EMBEDDING_MODEL` | Modelo usado para gerar os embeddings |
| `OPENAI_LLM_MODEL` | Modelo usado para gerar as respostas |
| `DATABASE_URL` | String de conexão do Postgres (o prefixo `postgresql+psycopg://` é obrigatório) |
| `PG_VECTOR_COLLECTION_NAME` | Nome da collection onde os vetores serão armazenados |
| `PDF_PATH` | Caminho do PDF a ser ingerido |
 
### 5. Subir o banco de dados
 
```bash
docker compose up -d
```
 
O compose sobe o Postgres com pgVector e um serviço auxiliar que cria a extensão `vector` automaticamente.
 
### 6. Executar a ingestão do PDF
 
```bash
python src/ingest.py
```
 
Saída esperada:
 
```
Ingestão concluída: N chunks salvos.
```
 
### 7. Rodar o chat
 
```bash
python src/chat.py
```
 
---
 
## Exemplos de uso
 
```
Faça sua pergunta (digite 'sair' para encerrar):
 
PERGUNTA: qual faturamento do alfa saude ltda?
RESPOSTA: R$ 131.151.997,92
 
PERGUNTA: qual faturamento do alfa saude?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
 
PERGUNTA: qual é a raiz quadrada de 9?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
 
PERGUNTA: sair
Encerrando.
```
 
**Observações sobre os testes:**
 
- **Pergunta com o nome completo da empresa:** o modelo encontra o valor no contexto e responde corretamente.
- **Pergunta com o nome incompleto ("alfa saude"):** o modelo responde que não tem a informação. Esse comportamento segue a regra do prompt de usar apenas o que está *explicitamente* no contexto. Como o nome exato da empresa no PDF é "Alfa Saúde Ltda", o modelo prefere não supor que se trata da mesma empresa.
- **Pergunta de conhecimento geral (raiz quadrada de 9):** mesmo sendo uma pergunta trivial, a resposta não está no PDF, então o modelo não usa conhecimento externo.
 
---
 
## Solução de problemas
 
**Erro de dimensão do vetor após trocar o modelo de embeddings**
 
A tabela de vetores é criada na primeira ingestão com a dimensão do modelo escolhido. Se você trocar o modelo de embeddings, apague o volume do banco e refaça a ingestão:
 
```bash
docker compose down -v
docker compose up -d
python src/ingest.py
```
 
**Modelo não encontrado (erro 404 / `model_not_found`)**
 
O modelo foi descontinuado ou não está disponível para a sua conta. Para listar os modelos disponíveis para a sua chave:
 
```bash
python -c "from openai import OpenAI; from dotenv import load_dotenv; load_dotenv(); print(sorted(m.id for m in OpenAI().models.list()))"
```
 
Depois, atualize o `OPENAI_LLM_MODEL` no `.env`. Trocar apenas a LLM **não** exige refazer a ingestão.
 
**Erro de conexão com o banco**
 
Confira se o container está rodando (`docker ps` deve listar `postgres_rag`) e se a `DATABASE_URL` começa com `postgresql+psycopg://`.
 
**`ModuleNotFoundError: search`**
 
Execute os scripts a partir da raiz do projeto: `python src/chat.py`.
 