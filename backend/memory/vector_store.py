"""
ChromaDB vector store for long-term agent memory
Stores user goals, conversations, skills, and recommendations
"""
import json
import logging
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from core.config import settings

logger = logging.getLogger(__name__)

# Global ChromaDB client
_client: Optional[chromadb.PersistentClient] = None


def init_vector_store():
    """Initialize ChromaDB persistent client"""
    global _client
    _client = chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_DIR,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    logger.info(f"ChromaDB initialized at {settings.CHROMA_PERSIST_DIR}")


def get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        init_vector_store()
    return _client


def get_collection(name: str):
    """Get or create a named collection"""
    client = get_client()
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )


class UserMemory:
    """Per-user memory management using ChromaDB collections"""

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.collection_name = f"user_{user_id}_memory"
        self.collection = get_collection(self.collection_name)

    def add_memory(
        self,
        memory_id: str,
        content: str,
        memory_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Add a memory entry with metadata"""
        meta = {"type": memory_type, "user_id": self.user_id}
        if metadata:
            meta.update(metadata)

        # ChromaDB requires string values in metadata
        meta = {k: str(v) for k, v in meta.items()}

        try:
            self.collection.upsert(
                ids=[f"{self.user_id}_{memory_id}"],
                documents=[content],
                metadatas=[meta],
            )
            logger.debug(f"Memory added: {memory_type} for user {self.user_id}")
        except Exception as e:
            logger.error(f"Failed to add memory: {e}")

    def search_memory(
        self, query: str, n_results: int = 5, memory_type: Optional[str] = None
    ) -> List[Dict]:
        """Search relevant memories by semantic similarity"""
        try:
            where = {"user_id": str(self.user_id)}
            if memory_type:
                where["type"] = memory_type

            results = self.collection.query(
                query_texts=[query],
                n_results=min(n_results, max(1, self.collection.count())),
                where=where if self.collection.count() > 0 else None,
            )

            memories = []
            if results["documents"]:
                for doc, meta, dist in zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0],
                ):
                    memories.append(
                        {"content": doc, "metadata": meta, "relevance": 1 - dist}
                    )
            return memories
        except Exception as e:
            logger.error(f"Memory search failed: {e}")
            return []

    def get_all_memories(self, memory_type: Optional[str] = None) -> List[Dict]:
        """Get all memories optionally filtered by type"""
        try:
            where = {"user_id": str(self.user_id)}
            if memory_type:
                where["type"] = memory_type

            count = self.collection.count()
            if count == 0:
                return []

            results = self.collection.get(where=where)
            memories = []
            for doc, meta in zip(results["documents"], results["metadatas"]):
                memories.append({"content": doc, "metadata": meta})
            return memories
        except Exception as e:
            logger.error(f"Get all memories failed: {e}")
            return []

    def save_conversation(self, role: str, content: str, timestamp: str):
        """Persist a chat message to memory"""
        mem_id = f"conv_{timestamp}_{role}"
        self.add_memory(
            memory_id=mem_id,
            content=f"[{role.upper()}]: {content}",
            memory_type="conversation",
            metadata={"role": role, "timestamp": timestamp},
        )

    def save_skill_profile(self, skills: List[str], skill_gaps: List[str]):
        """Save extracted skills to memory"""
        content = f"Skills: {', '.join(skills)}\nSkill gaps: {', '.join(skill_gaps)}"
        self.add_memory(
            memory_id="skill_profile",
            content=content,
            memory_type="skills",
        )

    def save_goal(self, goal: str):
        """Save user career goal"""
        self.add_memory(
            memory_id="career_goal",
            content=f"Career goal: {goal}",
            memory_type="goal",
        )

    def save_roadmap(self, roadmap_summary: str):
        """Save roadmap summary"""
        self.add_memory(
            memory_id="roadmap_latest",
            content=roadmap_summary,
            memory_type="roadmap",
        )

    def get_context_for_chat(self, query: str) -> str:
        """Build context string from relevant memories for chat"""
        memories = self.search_memory(query, n_results=8)
        if not memories:
            return ""

        context_parts = []
        for m in memories:
            if m["relevance"] > 0.3:
                context_parts.append(m["content"])

        return "\n".join(context_parts)
