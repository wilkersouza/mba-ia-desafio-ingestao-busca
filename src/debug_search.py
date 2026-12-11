import os
import sys
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

store = PGVector(
    embeddings=OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL")),
    collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
    connection=os.getenv("DATABASE_URL"),
    use_jsonb=True,
)

pergunta = " ".join(sys.argv[1:]) or "Qual o faturamento da empresa X?"
results = store.similarity_search_with_score(pergunta, k=10)

for i, (doc, score) in enumerate(results, 1):
    print(f"\n===== #{i} | score: {score:.4f} | página: {doc.metadata.get('page')} =====")
    print(doc.page_content[:500])