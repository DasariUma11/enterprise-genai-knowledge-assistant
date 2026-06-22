#!/usr/bin/env python3
"""Index sample documents into the vector store for demo/testing."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app.services.document_ingestion import ingest_document
from app.services.chroma_vector_store import chroma_vector_store

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"


def main():
    if not SAMPLE_DIR.exists():
        print(f"Sample directory not found: {SAMPLE_DIR}")
        return

    files = list(SAMPLE_DIR.glob("*"))
    if not files:
        print("No sample files found.")
        return

    print(f"Indexing {len(files)} sample file(s)...")
    for file_path in files:
        if file_path.is_file() and not file_path.name.startswith("."):
            content = file_path.read_bytes()
            try:
                doc = ingest_document(file_path.name, content)
                result = chroma_vector_store.add_document(doc)
                print(f"  {result['filename']}: {result['status']} ({result.get('chunks_added', 0)} chunks)")
            except Exception as exc:
                print(f"  {file_path.name}: FAILED - {exc}")

    stats = chroma_vector_store.get_collection_stats()
    print(f"\nDone. Total chunks in knowledge base: {stats.get('total_chunks', 0)}")


if __name__ == "__main__":
    main()
