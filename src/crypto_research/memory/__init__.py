"""Persistent memory storage using ChromaDB for research history and comparison."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMADB = True
except ImportError:
    HAS_CHROMADB = False


class ResearchMemory:
    """Persistent storage for research results using ChromaDB."""

    def __init__(self, path: str = "./memory", collection: str = "crypto_research"):
        if not HAS_CHROMADB:
            raise ImportError("chromadb required: pip install chromadb")

        self.client = chromadb.PersistentClient(
            path=path,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection,
            metadata={"hnsw:space": "cosine"},
        )

    def store(self, project: str, report: dict[str, Any], metadata: Optional[dict] = None):
        """
        Store a research report.

        Args:
            project: Project name
            report: Research report data
            metadata: Optional metadata (focus areas, timestamp, etc.)
        """
        import uuid
        doc_id = f"{project.lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

        # Extract text content for embedding
        content = report.get("content", "")
        if isinstance(content, dict):
            content = json.dumps(content)

        meta = {
            "project": project,
            "timestamp": datetime.now().isoformat(),
            "format": report.get("format", "unknown"),
            **(metadata or {}),
        }

        self.collection.add(
            ids=[doc_id],
            documents=[content],
            metadatas=[meta],
        )
        return doc_id

    def search(self, query: str, n_results: int = 5) -> list[dict[str, Any]]:
        """
        Search stored research by semantic similarity.

        Args:
            query: Search query
            n_results: Number of results to return

        Returns:
            List of matching research results.
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
        )

        matches = []
        for i, doc in enumerate(results["documents"][0]):
            matches.append({
                "content": doc,
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i] if results.get("distances") else None,
            })
        return matches

    def list_projects(self) -> list[dict[str, Any]]:
        """List all stored projects with metadata."""
        results = self.collection.get()
        projects = {}
        for meta in results["metadatas"]:
            name = meta.get("project", "unknown")
            if name not in projects:
                projects[name] = {
                    "project": name,
                    "count": 0,
                    "latest": meta.get("timestamp"),
                }
            projects[name]["count"] += 1
            ts = meta.get("timestamp", "")
            if ts > projects[name]["latest"]:
                projects[name]["latest"] = ts

        return sorted(projects.values(), key=lambda x: x["latest"], reverse=True)

    def get_history(self, project: str, limit: int = 10) -> list[dict[str, Any]]:
        """Get research history for a specific project."""
        # Get all and filter client-side (more reliable for small collections)
        results = self.collection.get()

        entries = []
        for i, doc in enumerate(results["documents"]):
            meta = results["metadatas"][i]
            if meta.get("project") == project:
                entries.append({
                    "content": doc,
                    "metadata": meta,
                })

        # Sort by timestamp descending
        entries.sort(key=lambda x: x["metadata"].get("timestamp", ""), reverse=True)
        return entries[:limit]

    def compare(self, projects: list[str]) -> dict[str, Any]:
        """Get latest research for multiple projects for comparison."""
        comparison = {}
        for project in projects:
            history = self.get_history(project, limit=1)
            if history:
                comparison[project] = history[0]
            else:
                comparison[project] = None
        return comparison
