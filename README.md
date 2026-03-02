# Desafio MBA Engenharia de Software com IA - Full Cycle

## Como executar

### 1) Subir banco com pgvector

```bash
docker compose up -d
```

### 2) Criar e ativar ambiente virtual

```bash
python -m venv venv
source venv/bin/activate
```

### 3) Instalar dependências

```bash
pip install -r requirements.txt
```

### 4) Configurar variáveis de ambiente

Copie o arquivo de exemplo:

```bash
cp .env.example .env
```

Preencha no `.env`:

- `OPENAI_API_KEY`
- `OPENAI_EMBEDDING_MODEL` (padrão: `text-embedding-3-small`)
- `OPENAI_CHAT_MODEL` (padrão: `gpt-4o-mini`)
- `POSTGRES_USER` (exemplo: `postgres`)
- `POSTGRES_PASSWORD` (obrigatório)
- `POSTGRES_DB` (exemplo: `rag`)
- `DATABASE_URL` (exemplo: `postgresql://postgres:SUA_SENHA@localhost:5432/rag`)
- `PG_VECTOR_COLLECTION_NAME` (exemplo: `default`)
- `PDF_PATH` (exemplo: `document.pdf`)

Importante: a senha usada em `DATABASE_URL` deve ser a mesma de `POSTGRES_PASSWORD`.

### 5) Ingerir documento PDF

```bash
python src/ingest.py
```

### 6) Iniciar chat

```bash
python src/chat.py
```

Digite perguntas no terminal e use `sair` para encerrar.