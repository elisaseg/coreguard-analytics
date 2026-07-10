"""
ingest.py
---------
Etapa 1 del challenge: procesamiento del documento no estructurado (PDF).

Carga el manual de cumplimiento en PDF, lo divide en fragmentos (chunks)
y construye un índice vectorial (FAISS) usando embeddings locales
(HuggingFace) para que el agente pueda buscar información relevante
mediante RAG (Retrieval-Augmented Generation).

El índice se guarda en disco (vectorstore/) para no tener que
reprocesar el PDF cada vez que se ejecuta el agente.
"""
import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(BASE_DIR, "data", "politicas_cumplimiento.pdf")
VECTORSTORE_DIR = os.path.join(BASE_DIR, "vectorstore")

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def build_vectorstore(pdf_path: str = PDF_PATH, persist_dir: str = VECTORSTORE_DIR) -> FAISS:
    """Carga el PDF, lo trocea y construye/persiste el índice FAISS."""
    print(f"[ingest] Cargando PDF desde: {pdf_path}")
    loader = PyPDFLoader(pdf_path)
    documents = loader.load()

    print(f"[ingest] {len(documents)} páginas cargadas. Dividiendo en chunks...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    print(f"[ingest] {len(chunks)} chunks generados.")

    print(f"[ingest] Generando embeddings con '{EMBEDDING_MODEL}' (puede tardar la primera vez)...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(persist_dir)
    print(f"[ingest] Índice vectorial guardado en: {persist_dir}")
    return vectorstore


def load_vectorstore(persist_dir: str = VECTORSTORE_DIR) -> FAISS:
    """Carga un índice FAISS ya construido. Si no existe, lo construye."""
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    if os.path.exists(persist_dir):
        return FAISS.load_local(persist_dir, embeddings, allow_dangerous_deserialization=True)
    return build_vectorstore(persist_dir=persist_dir)


if __name__ == "__main__":
    build_vectorstore()
