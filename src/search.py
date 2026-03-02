import os
from dotenv import load_dotenv
from openai import OpenAI
import psycopg

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
PG_VECTOR_COLLECTION_NAME = os.getenv("PG_VECTOR_COLLECTION_NAME", "default")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")

PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

def _vector_literal(values: list[float]) -> str:
  return "[" + ",".join(str(value) for value in values) + "]"


def _get_context(question: str, top_k: int = 10) -> str:
  if not DATABASE_URL:
    raise ValueError("Defina DATABASE_URL no .env")
  if not OPENAI_API_KEY:
    raise ValueError("Defina OPENAI_API_KEY no .env")

  client = OpenAI(api_key=OPENAI_API_KEY)
  embedding_response = client.embeddings.create(
    model=OPENAI_EMBEDDING_MODEL,
    input=question,
  )
  question_embedding = embedding_response.data[0].embedding

  with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
      cur.execute(
        """
        SELECT content
        FROM rag_documents
        WHERE collection_name = %s
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
        """,
        (PG_VECTOR_COLLECTION_NAME, _vector_literal(question_embedding), top_k),
      )
      rows = cur.fetchall()

  contexts = [row[0] for row in rows if row and row[0]]
  return "\n\n".join(contexts)


def search_prompt(question=None):
  if not question:
    return None
  if not OPENAI_API_KEY:
    raise ValueError("Defina OPENAI_API_KEY no .env")

  context = _get_context(question)
  if not context:
    return "Não tenho informações necessárias para responder sua pergunta."

  client = OpenAI(api_key=OPENAI_API_KEY)
  prompt = PROMPT_TEMPLATE.format(contexto=context, pergunta=question)

  completion = client.chat.completions.create(
    model=OPENAI_CHAT_MODEL,
    messages=[
      {"role": "system", "content": "Você é um assistente que responde estritamente com base no contexto fornecido."},
      {"role": "user", "content": prompt},
    ],
    temperature=0,
  )

  return completion.choices[0].message.content