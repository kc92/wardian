"""
RAG embedding generation for knowledge base.
Uses OpenAI's text-embedding-3-small model.
"""

import os
from typing import List, Dict, Any, Optional
import logging
from sqlalchemy.orm import Session
from sqlalchemy import text
from openai import OpenAI
import time

logger = logging.getLogger(__name__)


class RAGEmbeddings:
    """Handles RAG embedding generation and similarity search."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize RAG embeddings client.

        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        self.client = OpenAI(api_key=self.api_key)
        self.model = "text-embedding-3-small"
        self.embedding_dimensions = 1536

        # Query caching configuration (B3.2)
        self.query_cache = {}
        self.cache_ttl = 600  # 10 minutes (longer than Claude cache)

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI.

        Args:
            text: Text to generate embedding for

        Returns:
            List of float values representing the embedding vector
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    def create_rule_embedding(
        self,
        db: Session,
        content_text: str,
        content_type: str = "server_rule",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Create and store an embedding for server rules.

        Args:
            db: Database session
            content_text: The rule or example text
            content_type: Type of content (server_rule, moderation_example, etc.)
            metadata: Optional metadata dict

        Returns:
            dict with embedding info
        """
        from src.db.models import RagEmbedding

        try:
            # Generate embedding
            embedding_vector = self.generate_embedding(content_text)

            # Create database record
            embedding = RagEmbedding(
                content_type=content_type,
                content_text=content_text,
                embedding=embedding_vector,
                metadata_json=metadata or {},
                is_active=True,
            )

            db.add(embedding)
            db.commit()
            db.refresh(embedding)

            logger.info(f"Created embedding for {content_type}: {content_text[:50]}...")

            return {
                "id": embedding.id,
                "content_type": content_type,
                "content_text": content_text,
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create rule embedding: {e}")
            raise

    def search_similar_rules(
        self,
        db: Session,
        query: str,
        limit: int = 5,
        content_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar rules using vector similarity.

        Args:
            db: Database session
            query: Query text to find similar rules
            limit: Maximum number of results
            content_type: Optional filter by content type

        Returns:
            List of dicts with similar rules and their distances
        """
        # Check cache first
        cache_key = f"{query}|{limit}|{content_type}"
        cached_result = self._get_cached_search(cache_key)
        if cached_result:
            logger.debug(f"RAG cache hit for query: {query[:50]}")
            return cached_result

        start_time = time.time()

        try:
            # Generate query embedding
            query_embedding = self.generate_embedding(query)

            # Build optimized SQL query with parameterized embedding
            embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"

            # Use prepared statement with index hint
            if content_type:
                sql = text("""
                    SELECT id, content_type, content_text, metadata_json,
                           embedding <=> :embedding::vector AS distance
                    FROM rag_embeddings
                    WHERE is_active = true AND content_type = :content_type
                    ORDER BY embedding <=> :embedding::vector
                    LIMIT :limit
                """)
                params = {
                    "embedding": embedding_str,
                    "content_type": content_type,
                    "limit": limit
                }
            else:
                sql = text("""
                    SELECT id, content_type, content_text, metadata_json,
                           embedding <=> :embedding::vector AS distance
                    FROM rag_embeddings
                    WHERE is_active = true
                    ORDER BY embedding <=> :embedding::vector
                    LIMIT :limit
                """)
                params = {
                    "embedding": embedding_str,
                    "limit": limit
                }

            result = db.execute(sql, params).fetchall()

            results = []
            for row in result:
                results.append({
                    "id": row[0],
                    "content_type": row[1],
                    "content_text": row[2],
                    "metadata": row[3],
                    "distance": float(row[4]),
                })

            duration_ms = (time.time() - start_time) * 1000
            logger.info(f"RAG retrieval completed in {duration_ms:.1f}ms for query: {query[:50]}")

            # Cache the result
            self._cache_search(cache_key, results)

            return results

        except Exception as e:
            logger.error(f"Failed to search similar rules: {e}")
            raise

    def build_rag_context(
        self,
        db: Session,
        query: str,
        limit: int = 3,
    ) -> str:
        """
        Build RAG context string for Claude prompt.

        Args:
            db: Database session
            query: Query to find relevant context
            limit: Number of similar items to include

        Returns:
            Formatted string with relevant rules and examples
        """
        try:
            similar = self.search_similar_rules(db, query, limit=limit)

            if not similar:
                return ""

            context_lines = ["Relevant rules and examples:"]
            for item in similar:
                context_lines.append(f"- {item['content_text']}")

            return "\n".join(context_lines)

        except Exception as e:
            logger.error(f"Failed to build RAG context: {e}")
            return ""

    def _get_cached_search(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """
        Retrieve cached search results if available and not expired.

        Args:
            cache_key: Cache key to lookup

        Returns:
            Cached results list or None if not found/expired
        """
        if cache_key in self.query_cache:
            cached_entry = self.query_cache[cache_key]
            age = time.time() - cached_entry["timestamp"]

            if age < self.cache_ttl:
                return cached_entry["results"]
            else:
                del self.query_cache[cache_key]

        return None

    def _cache_search(self, cache_key: str, results: List[Dict[str, Any]]):
        """
        Cache search results with timestamp.

        Args:
            cache_key: Cache key
            results: Results list to cache
        """
        self.query_cache[cache_key] = {
            "results": results,
            "timestamp": time.time(),
        }

        # Limit cache size
        if len(self.query_cache) > 500:
            oldest_keys = sorted(
                self.query_cache.keys(),
                key=lambda k: self.query_cache[k]["timestamp"]
            )[:50]
            for key in oldest_keys:
                del self.query_cache[key]
