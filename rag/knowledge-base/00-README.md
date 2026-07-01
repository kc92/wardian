# RAG Knowledge Base
## AI Game Moderator Intelligence Foundation

---

This directory contains the initial knowledge base that will be embedded and used for Retrieval-Augmented Generation (RAG) to make better moderation decisions.

## Structure

```
knowledge-base/
├── 01-moderation-guidelines/    # Core moderation principles
├── 02-game-knowledge/            # Game-specific context
├── 03-policy-templates/          # Sample server rules
├── 04-case-studies/              # Example scenarios with decisions
└── embeddings.jsonl              # Ready-to-embed format
```

## Usage

These text files will be:
1. Embedded using Claude API or similar
2. Stored in PostgreSQL with pgvector
3. Retrieved during moderation decisions for context
4. Continuously updated based on manual reviews

## Embedding Process

```python
# 1. Load knowledge base
knowledge = load_all_knowledge_files()

# 2. Generate embeddings
for item in knowledge:
    embedding = await generate_embedding(item.text)

    await db.execute("""
        INSERT INTO rag_embeddings (content_type, content_id, content_text, embedding, metadata)
        VALUES ($1, $2, $3, $4, $5)
    """, item.type, item.id, item.text, embedding, item.metadata)

# 3. Create vector index
await db.execute("CREATE INDEX ON rag_embeddings USING ivfflat (embedding vector_cosine_ops)")
```

## Content Guidelines

Each knowledge item should:
- Be self-contained (understandable without other context)
- Include specific examples
- Provide clear reasoning
- Be 100-300 words
- Use consistent formatting

---

**Total Knowledge Items:** ~100 (target for MVP)
**Coverage:** Moderation guidelines, game knowledge, examples
