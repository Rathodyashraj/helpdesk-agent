"""Vector store: Ollama embeddings + persistent ChromaDB collection."""
from functools import lru_cache

import chromadb
import ollama

from helpdesk import config
from helpdesk.rag.chunker import load_all_chunks

# nomic-embed-text expects task prefixes; other embedding models simply ignore them.
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


@lru_cache(maxsize=1)
def _ollama() -> ollama.Client:
    return ollama.Client(host=config.OLLAMA_API_BASE)


def embed(texts: list[str]) -> list[list[float]]:
    return _ollama().embed(model=config.EMBED_MODEL, input=texts)["embeddings"]


@lru_cache(maxsize=1)
def _chroma() -> chromadb.api.ClientAPI:
    config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def get_collection():
    return _chroma().get_or_create_collection(
        name=config.COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )


def build_index() -> int:
    """(Re)build the collection from every markdown file in data/docs. Returns #chunks."""
    chunks = load_all_chunks(config.DOCS_DIR)
    client = _chroma()
    try:
        client.delete_collection(config.COLLECTION_NAME)
    except Exception:
        pass
    collection = get_collection()
    embeddings = embed([DOC_PREFIX + c.embedding_text() for c in chunks])
    collection.add(
        ids=[c.chunk_id for c in chunks],
        embeddings=embeddings,
        documents=[c.text for c in chunks],
        metadatas=[{
            "citation": c.citation, "source": c.source, "doc_title": c.doc_title,
            "section": c.section, "subsection": c.subsection,
        } for c in chunks],
    )
    return len(chunks)


def search(query: str, k: int | None = None) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        raise RuntimeError("Vector store is empty. Run:  python -m helpdesk.rag.ingest")
    result = collection.query(
        query_embeddings=embed([QUERY_PREFIX + query]),
        n_results=k or config.TOP_K,
    )
    hits = []
    for doc, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        hits.append({
            "citation": meta["citation"],
            "section": f'{meta["section"]} > {meta["subsection"]}',
            "text": doc,
            "similarity": round(1 - dist, 3),
        })
    return hits
