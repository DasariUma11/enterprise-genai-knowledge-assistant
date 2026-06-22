"""Vector store: chunking, embedding, and ChromaDB persistence."""

from typing import Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.app_settings import settings
from app.utils.app_logging import get_logger

logger = get_logger(__name__)

COLLECTION_NAME = "enterprise_documents"


def _chroma_client_settings() -> ChromaSettings:
    return ChromaSettings(anonymized_telemetry=settings.anonymized_telemetry)


class ChromaVectorStore:
    def __init__(self) -> None:
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self._embeddings: Optional[GoogleGenerativeAIEmbeddings] = None
        self._store: Optional[Chroma] = None

    def _ensure_api_key(self) -> None:
        if not settings.google_api_key:
            raise ValueError(
                "GOOGLE_API_KEY is not configured. Set it in your .env file."
            )

    @property
    def embeddings(self) -> GoogleGenerativeAIEmbeddings:
        if self._embeddings is None:
            self._ensure_api_key()
            self._embeddings = GoogleGenerativeAIEmbeddings(
                model=settings.embedding_model,
                google_api_key=settings.google_api_key,
            )
        return self._embeddings

    @property
    def store(self) -> Chroma:
        if self._store is None:
            self._store = Chroma(
                collection_name=COLLECTION_NAME,
                embedding_function=self.embeddings,
                persist_directory=str(settings.chroma_dir),
                client_settings=_chroma_client_settings(),
            )
        return self._store

    def check_existing_document(self, version_hash: str) -> bool:
        """Return True if a document with this hash already exists."""
        try:
            client = chromadb.PersistentClient(
                path=str(settings.chroma_dir),
                settings=_chroma_client_settings(),
            )
            collection = client.get_or_create_collection(COLLECTION_NAME)
            results = collection.get(where={"version_hash": version_hash})
            return bool(results and results.get("ids"))
        except Exception as exc:
            logger.warning("Duplicate check failed: %s", exc)
            return False

    def add_document(self, doc: Dict) -> Dict:
        """Chunk, embed, and store a parsed document."""
        version_hash = doc["version_hash"]
        if self.check_existing_document(version_hash):
            logger.info("Document %s already indexed (hash=%s)", doc["filename"], version_hash)
            return {
                "filename": doc["filename"],
                "status": "skipped",
                "message": "Document already exists in knowledge base.",
                "chunks_added": 0,
            }

        chunks = self.text_splitter.split_text(doc["text"])
        if not chunks:
            raise ValueError(f"No chunks produced for {doc['filename']}")

        metadatas = [
            {
                "filename": doc["filename"],
                "extension": doc["extension"],
                "version_hash": version_hash,
                "chunk_index": i,
                "total_chunks": len(chunks),
            }
            for i in range(len(chunks))
        ]
        ids = [f"{version_hash}_{i}" for i in range(len(chunks))]

        self.store.add_texts(texts=chunks, metadatas=metadatas, ids=ids)
        logger.info("Indexed %s with %d chunks", doc["filename"], len(chunks))

        return {
            "filename": doc["filename"],
            "status": "indexed",
            "message": "Document successfully indexed.",
            "chunks_added": len(chunks),
            "version_hash": version_hash,
        }

    def similarity_search(self, query: str, top_k: Optional[int] = None) -> List[Dict]:
        """Retrieve top-K relevant chunks using cosine similarity."""
        k = top_k or settings.top_k_results
        docs = self.store.similarity_search_with_score(query, k=k)

        results = []
        for document, score in docs:
            results.append(
                {
                    "content": document.page_content,
                    "metadata": document.metadata,
                    "similarity_score": round(float(score), 4),
                }
            )
        return results

    def get_collection_stats(self) -> Dict:
        try:
            client = chromadb.PersistentClient(
                path=str(settings.chroma_dir),
                settings=_chroma_client_settings(),
            )
            collection = client.get_or_create_collection(COLLECTION_NAME)
            return {"total_chunks": collection.count()}
        except Exception:
            return {"total_chunks": 0}


chroma_vector_store = ChromaVectorStore()
