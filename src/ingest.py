import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

for var in ("OPENAI_API_KEY", "DATABASE_URL", "PG_VECTOR_COLLECTION_NAME", "PDF_PATH"):
    if not os.getenv(var):
        raise RuntimeError(f"Variável de ambiente {var} não definida")


def ingest_pdf():
    docs = PyPDFLoader(os.getenv("PDF_PATH")).load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    if not chunks:
        print("Nenhum conteúdo encontrado no PDF.")
        return

    for c in chunks:
        c.metadata = {k: v for k, v in c.metadata.items() if v not in ("", None)}

    embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL"))
    store = PGVector(
        embeddings=embeddings,
        collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
        connection=os.getenv("DATABASE_URL"),
        use_jsonb=True,
    )
    ids = [f"doc-{i}" for i in range(len(chunks))]
    store.add_documents(documents=chunks, ids=ids)
    print(f"Ingestão concluída: {len(chunks)} chunks salvos.")


if __name__ == "__main__":
    ingest_pdf()