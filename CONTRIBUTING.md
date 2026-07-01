# Contributing to Wardian

Thanks for your interest in contributing! Wardian is a free, self-hostable AI
moderation platform for game communities, and contributions of all kinds are
welcome — bug reports, features, docs, and new game integrations.

## Ways to contribute

- **Report bugs** — open an issue with steps to reproduce, expected vs. actual
  behavior, and your environment (OS, Python/Node versions).
- **Suggest features** — open an issue describing the use case before opening a
  large PR, so we can agree on the approach.
- **Add a game integration** — see `MULTI_GAME_INTEGRATION_GUIDE.md`. Plugins
  live under `minecraft-plugin/`, `rust-plugin/`, `gmod-addon/`,
  `fivem-resource/`, and `zomboid-mod/`.
- **Improve docs** — the `docs/` folder holds architecture, deployment, and
  development guides.

## Development setup

See the [README](README.md) for the full local setup. In short:

```bash
# Backend (FastAPI)
cd ai-backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # fill in your own keys
alembic upgrade head
uvicorn src.main:app --reload

# Dashboard (React + Vite)
cd dashboard
npm install
npm run dev
```

You will need a PostgreSQL database, a Redis instance, and an Anthropic API key.

## Pull request guidelines

1. Fork the repo and create a feature branch (`git checkout -b feature/my-thing`).
2. Keep changes focused — one logical change per PR.
3. Add or update tests where it makes sense. Backend tests run with `pytest`.
4. Make sure the backend imports cleanly and the dashboard builds before pushing.
5. **Never commit secrets.** Real API keys, database URLs, or tokens must never
   appear in the repo. Use `.env` (which is git-ignored) and update
   `.env.example` with placeholders only.
6. Open the PR against `main` with a clear description of what and why.

## Security

If you discover a security vulnerability, please follow the process in
[SECURITY.md](SECURITY.md) rather than opening a public issue.

## License

By contributing, you agree that your contributions will be licensed under the
MIT License that covers this project.
