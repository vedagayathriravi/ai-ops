"""Persistent FAISS storage and retrieval for SOP document chunks."""

import json
from pathlib import Path

from filelock import FileLock
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class IndexNotReady(RuntimeError):
    """Raised when no SOP documents have been indexed."""


class EmbeddingModelMismatch(RuntimeError):
    """Raised when an existing index uses a different embedding model."""


class RAGRepository:
    """Manage a process-safe local FAISS index and ingestion manifest."""

    def __init__(
        self, index_path: Path, embeddings: Embeddings, embedding_model: str
    ) -> None:
        self._index_path = index_path
        self._embeddings = embeddings
        self._embedding_model = embedding_model
        self._manifest_path = index_path / "manifest.json"
        index_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = FileLock(f"{index_path}.lock")

    def _read_manifest(self) -> dict:
        if not self._manifest_path.exists():
            return {"embedding_model": self._embedding_model, "documents": {}}
        manifest = json.loads(self._manifest_path.read_text(encoding="utf-8"))
        if manifest.get("embedding_model") != self._embedding_model:
            raise EmbeddingModelMismatch(
                "The FAISS index was created with a different embedding model"
            )
        return manifest

    def _load_store(self) -> FAISS:
        if not (self._index_path / "index.faiss").exists():
            raise IndexNotReady("No SOP documents have been indexed")
        # Deserialization is safe only because this application exclusively owns
        # the configured index directory; never point it at untrusted files.
        return FAISS.load_local(
            str(self._index_path),
            self._embeddings,
            allow_dangerous_deserialization=True,
        )

    def known_hashes(self) -> set[str]:
        """Return content hashes already committed to the index."""
        with self._lock:
            return set(self._read_manifest()["documents"])

    def add_documents(
        self, documents: list[Document], document_entries: dict[str, dict]
    ) -> tuple[int, int]:
        """Embed chunks, persist FAISS, and record source hashes under one lock."""
        if not documents:
            return 0, 0
        self._index_path.mkdir(parents=True, exist_ok=True)
        with self._lock:
            manifest = self._read_manifest()
            new_hashes = set(document_entries).difference(manifest["documents"])
            if not new_hashes:
                return 0, 0
            documents = [
                document
                for document in documents
                if document.metadata.get("document_hash") in new_hashes
            ]
            document_entries = {
                digest: entry
                for digest, entry in document_entries.items()
                if digest in new_hashes
            }
            if (self._index_path / "index.faiss").exists():
                store = self._load_store()
                store.add_documents(documents)
            else:
                store = FAISS.from_documents(documents, self._embeddings)
            store.save_local(str(self._index_path))
            manifest["documents"].update(document_entries)
            self._manifest_path.write_text(
                json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
            )
            return len(document_entries), len(documents)

    def search(self, query: str, top_k: int) -> list[tuple[Document, float]]:
        """Return nearest SOP chunks and their FAISS distance scores."""
        with self._lock:
            self._read_manifest()
            store = self._load_store()
            return store.similarity_search_with_score(query, k=top_k)
