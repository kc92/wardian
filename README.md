# Wardian

**Open-source, self-hosted AI moderation for game communities.**

*"The Wardians protecting your community."*

Wardian analyzes in-game chat in real time with a large language model, takes or
recommends moderation actions (warn, mute, kick, ban), explains every decision,
and routes severe or low-confidence cases to a human review queue. It ships with
plugins for several games and a web dashboard for configuration, analytics, and
review.

> **Project status:** Wardian was originally built as a commercial SaaS. It has
> been re-released as a free, MIT-licensed project for self-hosting. The hosted
> service and its billing/subscription features have been removed — every install
> runs fully featured with no usage limits.

## Features

- **Real-time AI moderation** — chat is analyzed by Anthropic's Claude, with a
  pre-filter that avoids spending API calls on obviously-clean messages.
- **Explainable decisions** — each action stores the reasoning behind it.
- **Human review queue** — severe actions (kick/ban) and low-confidence calls are
  flagged for a moderator to approve, reject, or customize, with a full audit trail.
- **RAG knowledge base** — server-specific policies are embedded with `pgvector`
  so moderation reflects your own rules.
- **Multi-game plugins** — Minecraft (Spigot), Rust (Oxide), Garry's Mod (Lua),
  FiveM, and Project Zomboid, communicating over a shared WebSocket channel.
- **Web dashboard** — React + Vite UI for logs, analytics, player profiles,
  configuration, API keys, and the review queue.
- **Security-first** — JWT auth, hashed API keys, rate limiting, CSRF protection,
  security headers, and audit logging.

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.11+, FastAPI |
| Database | PostgreSQL 15+ with `pgvector` |
| Cache / rate limiting | Redis 7+ |
| AI | Anthropic Claude (moderation), OpenAI embeddings (RAG) |
| Dashboard | React 18, Vite, Tailwind CSS, React Router, Zustand |
| Minecraft plugin | Java 17, Spigot API, Maven |
| Packaging | Docker, Docker Compose |

## Repository layout

```
wardian/
├── ai-backend/          # FastAPI backend (moderation, review, accounts, RAG)
├── dashboard/           # React + Vite web dashboard
├── minecraft-plugin/    # Spigot plugin (Java/Maven)
├── rust-plugin/         # Rust (Oxide) plugin
├── gmod-addon/          # Garry's Mod addon (Lua)
├── fivem-resource/      # FiveM resource (Lua)
├── zomboid-mod/         # Project Zomboid mod (Lua)
├── discord-bot/         # Optional Discord bot
├── rag/                 # RAG knowledge base + embeddings
├── integration_tests/   # End-to-end integration tests
├── scripts/             # Database and utility scripts
├── docs/                # Architecture, deployment, security, development docs
└── docker-compose.yml   # Local development environment
```

## Quick start

### Prerequisites

- Python 3.11+, Node.js 18+
- PostgreSQL 15+ (with the `pgvector` extension) and Redis 7+
- An Anthropic API key (and an OpenAI key if you want RAG embeddings)
- Java 17 + Maven only if you are building the Minecraft plugin

### Backend

```bash
cd ai-backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # fill in your own keys — never commit this file
alembic upgrade head
uvicorn src.main:app --reload
```

The API serves interactive docs at `http://localhost:8000/docs`.

### Dashboard

```bash
cd dashboard
npm install
echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev
```

### Everything via Docker Compose

```bash
docker-compose up -d      # backend + PostgreSQL + Redis
docker-compose logs -f
```

### Minecraft plugin

```bash
cd minecraft-plugin
mvn clean package
cp target/*.jar /path/to/server/plugins/
# then set your API key and backend URL in the generated config.yml
```

See `MULTI_GAME_INTEGRATION_GUIDE.md` and the `docs/` folder for the other game
integrations and deployment details.

## Configuration

All configuration is via environment variables — see `ai-backend/.env.example`
for the full list. At minimum you need `DATABASE_URL`, `REDIS_URL`,
`ANTHROPIC_API_KEY`, and `API_KEY_SECRET`. Keep real secrets in `.env` (which is
git-ignored); commit only placeholders.

## Testing

```bash
cd ai-backend && pytest tests/ -v
cd integration_tests && pytest -v
```

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Please never
commit secrets, and report security issues per [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).
