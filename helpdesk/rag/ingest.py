"""Build the ChromaDB index from data/docs.   Usage:  python -m helpdesk.rag.ingest"""
from helpdesk import config
from helpdesk.rag.store import build_index

if __name__ == "__main__":
    n = build_index()
    print(f"Indexed {n} chunks from {config.DOCS_DIR} into {config.CHROMA_DIR} "
          f"(collection '{config.COLLECTION_NAME}', embeddings '{config.EMBED_MODEL}').")
