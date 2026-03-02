import os
from dotenv import load_dotenv
from pypdf import PdfReader
from openai import OpenAI
import psycopg

load_dotenv()

PDF_PATH = os.getenv("PDF_PATH")
DATABASE_URL = os.getenv("DATABASE_URL")
PG_VECTOR_COLLECTION_NAME = os.getenv("PG_VECTOR_COLLECTION_NAME", "default")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")


def _chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list[str]:
    if not text.strip():
        return []

    chunks: list[str] = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= text_length:
            break
        start = max(end - overlap, start + 1)

    return chunks


def _read_pdf_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    pages_text: list[str] = []
    for page in reader.pages:
        extracted = page.extract_text() or ""
        pages_text.append(extracted)
    return "\n".join(pages_text).strip()


def _vector_literal(values: list[float]) -> str:
    return "[" + ",".join(str(value) for value in values) + "]"

def ingest_pdf():
    if not PDF_PATH:
        raise ValueError("Defina PDF_PATH no .env")
    if not os.path.exists(PDF_PATH):
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {PDF_PATH}")
    if not DATABASE_URL:
        raise ValueError("Defina DATABASE_URL no .env")
    if not OPENAI_API_KEY:
        raise ValueError("Defina OPENAI_API_KEY no .env")

    raw_text = _read_pdf_text(PDF_PATH)
    chunks = _chunk_text(raw_text)

    if not chunks:
        print("Nenhum conteúdo de texto foi extraído do PDF.")
        return

    client = OpenAI(api_key=OPENAI_API_KEY)

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_documents (
                    id BIGSERIAL PRIMARY KEY,
                    collection_name TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding VECTOR NOT NULL
                );
                """
            )
            cur.execute(
                "DELETE FROM rag_documents WHERE collection_name = %s;",
                (PG_VECTOR_COLLECTION_NAME,),
            )

            for chunk in chunks:
                embedding_response = client.embeddings.create(
                    model=OPENAI_EMBEDDING_MODEL,
                    input=chunk,
                )
                embedding = embedding_response.data[0].embedding
                cur.execute(
                    """
                    INSERT INTO rag_documents (collection_name, content, embedding)
                    VALUES (%s, %s, %s::vector);
                    """,
                    (PG_VECTOR_COLLECTION_NAME, chunk, _vector_literal(embedding)),
                )

        conn.commit()

    print(f"Ingestão concluída: {len(chunks)} chunks armazenados.")


if __name__ == "__main__":
    ingest_pdf()