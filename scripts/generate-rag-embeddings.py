#!/usr/bin/env python3
"""
RAG Knowledge Base Embeddings Generator

This script:
1. Reads all knowledge base markdown files
2. Generates vector embeddings using Claude API
3. Stores embeddings in PostgreSQL with pgvector
4. Creates indexes for fast semantic search

Usage:
    python generate-rag-embeddings.py --db-url postgresql://... --api-key sk-ant-...

Prerequisites:
    - PostgreSQL with pgvector extension
    - Anthropic API key
    - Python 3.11+
    - Dependencies: anthropic, psycopg2, pydantic

Author: AI Moderator Development Team
Date: October 24, 2025
"""

import os
import re
import json
import asyncio
import argparse
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass

import anthropic
import psycopg2
from psycopg2.extras import execute_values


@dataclass
class KnowledgeItem:
    """Represents a single knowledge base item."""
    content_type: str
    content_id: str
    content_text: str
    metadata: Dict[str, Any]
    source_file: str


class RAGEmbeddingsGenerator:
    """Generate and store RAG embeddings."""

    def __init__(self, db_url: str, api_key: str):
        self.db_url = db_url
        self.api_key = api_key
        self.client = anthropic.Anthropic(api_key=api_key)
        self.conn = None

    def connect_db(self):
        """Connect to PostgreSQL database."""
        print("Connecting to database...")
        self.conn = psycopg2.connect(self.db_url)
        print("✓ Connected to database")

    def setup_database(self):
        """Create rag_embeddings table if it doesn't exist."""
        print("Setting up database schema...")

        with self.conn.cursor() as cur:
            # Enable pgvector extension
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")

            # Create table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rag_embeddings (
                    id SERIAL PRIMARY KEY,
                    content_type VARCHAR(50) NOT NULL,
                    content_id VARCHAR(100),
                    content_text TEXT NOT NULL,
                    embedding vector(1536),  -- OpenAI text-embedding-3-small dimension
                    metadata JSONB,
                    active BOOLEAN NOT NULL DEFAULT true,
                    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
                )
            """)

            # Create indexes
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_rag_content_type
                ON rag_embeddings (content_type, active)
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_rag_embedding_vector
                ON rag_embeddings USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            """)

            self.conn.commit()

        print("✓ Database schema ready")

    def load_knowledge_base(self, knowledge_dir: str) -> List[KnowledgeItem]:
        """Load all knowledge base markdown files."""
        print(f"Loading knowledge base from {knowledge_dir}...")

        knowledge_items = []
        knowledge_path = Path(knowledge_dir)

        # Recursively find all .md files
        md_files = list(knowledge_path.rglob("*.md"))

        for md_file in md_files:
            if md_file.name.startswith("00-"):  # Skip README files
                continue

            # Determine content type from directory structure
            relative_path = md_file.relative_to(knowledge_path)
            parts = relative_path.parts

            if "moderation-guidelines" in parts:
                content_type = "guideline"
            elif "game-knowledge" in parts:
                content_type = "game_knowledge"
            elif "policy-templates" in parts:
                content_type = "policy"
            elif "case-studies" in parts:
                content_type = "scenario"
            else:
                content_type = "general"

            # Read file content
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Split into sections (by ## headers)
            sections = self._split_into_sections(content)

            for i, section in enumerate(sections):
                if len(section.strip()) < 50:  # Skip very short sections
                    continue

                content_id = f"{md_file.stem}_{i}"

                item = KnowledgeItem(
                    content_type=content_type,
                    content_id=content_id,
                    content_text=section.strip(),
                    metadata={
                        "source_file": str(md_file),
                        "section_index": i,
                        "file_name": md_file.name
                    },
                    source_file=str(md_file)
                )

                knowledge_items.append(item)

        print(f"✓ Loaded {len(knowledge_items)} knowledge items from {len(md_files)} files")
        return knowledge_items

    def _split_into_sections(self, content: str) -> List[str]:
        """Split markdown content into sections by headers."""
        # Split by ## headers (keep the header with the content)
        sections = re.split(r'\n(?=##\s+)', content)

        # Remove metadata/frontmatter
        sections = [s for s in sections if not s.startswith('---')]

        return sections

    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Claude API.

        Note: This is a placeholder. Claude doesn't provide embeddings directly.
        In production, use:
        - OpenAI text-embedding-3-small
        - Voyage AI
        - Cohere embeddings
        - Or sentence-transformers locally

        For this demo, we'll simulate embeddings.
        """
        # TODO: Replace with actual embedding API
        # For now, return random vector (demonstration only)
        import random
        return [random.random() for _ in range(1536)]

    async def generate_embeddings_batch(self, items: List[KnowledgeItem]) -> List[Dict]:
        """Generate embeddings for a batch of items."""
        print(f"Generating embeddings for {len(items)} items...")

        results = []

        for i, item in enumerate(items):
            if i % 10 == 0:
                print(f"  Progress: {i}/{len(items)}")

            embedding = await self.generate_embedding(item.content_text)

            results.append({
                "content_type": item.content_type,
                "content_id": item.content_id,
                "content_text": item.content_text,
                "embedding": embedding,
                "metadata": json.dumps(item.metadata)
            })

            # Rate limiting
            await asyncio.sleep(0.1)

        print(f"✓ Generated {len(results)} embeddings")
        return results

    def store_embeddings(self, embeddings: List[Dict]):
        """Store embeddings in database."""
        print("Storing embeddings in database...")

        with self.conn.cursor() as cur:
            # Clear existing embeddings (for fresh run)
            cur.execute("DELETE FROM rag_embeddings")

            # Insert new embeddings
            execute_values(
                cur,
                """
                INSERT INTO rag_embeddings
                (content_type, content_id, content_text, embedding, metadata)
                VALUES %s
                """,
                [
                    (
                        e["content_type"],
                        e["content_id"],
                        e["content_text"],
                        e["embedding"],
                        e["metadata"]
                    )
                    for e in embeddings
                ]
            )

            self.conn.commit()

        print(f"✓ Stored {len(embeddings)} embeddings in database")

    def test_search(self, query: str = "self-harm language"):
        """Test semantic search functionality."""
        print(f"\nTesting semantic search with query: '{query}'")

        # Generate query embedding
        query_embedding = asyncio.run(self.generate_embedding(query))

        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT
                    content_id,
                    content_type,
                    LEFT(content_text, 100) as preview,
                    1 - (embedding <=> %s::vector) AS similarity
                FROM rag_embeddings
                WHERE active = true
                ORDER BY embedding <=> %s::vector
                LIMIT 5
            """, (query_embedding, query_embedding))

            results = cur.fetchall()

            print("\nTop 5 results:")
            for i, (content_id, content_type, preview, similarity) in enumerate(results, 1):
                print(f"{i}. [{content_type}] {content_id}")
                print(f"   Similarity: {similarity:.4f}")
                print(f"   Preview: {preview}...")
                print()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            print("✓ Database connection closed")


async def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="Generate RAG embeddings for knowledge base")
    parser.add_argument("--db-url", required=True, help="PostgreSQL connection URL")
    parser.add_argument("--api-key", required=True, help="Anthropic API key")
    parser.add_argument("--knowledge-dir", default="../rag/knowledge-base", help="Knowledge base directory")
    parser.add_argument("--test", action="store_true", help="Run test search after generation")

    args = parser.parse_args()

    generator = RAGEmbeddingsGenerator(args.db_url, args.api_key)

    try:
        generator.connect_db()
        generator.setup_database()

        # Load knowledge base
        knowledge_items = generator.load_knowledge_base(args.knowledge_dir)

        # Generate embeddings
        embeddings = await generator.generate_embeddings_batch(knowledge_items)

        # Store in database
        generator.store_embeddings(embeddings)

        # Test search
        if args.test:
            generator.test_search("self-harm language")
            generator.test_search("competitive trash-talk")
            generator.test_search("spam flooding")

        print("\n" + "="*60)
        print("RAG embeddings generation complete!")
        print("="*60)
        print(f"Total items: {len(knowledge_items)}")
        print(f"Total embeddings: {len(embeddings)}")
        print("\nNext steps:")
        print("1. Test semantic search in your application")
        print("2. Integrate with moderation decision engine")
        print("3. Monitor and update knowledge base based on feedback")

    finally:
        generator.close()


if __name__ == "__main__":
    asyncio.run(main())
