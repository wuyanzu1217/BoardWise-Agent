# Changelog

## 2.1.0 — model providers and deployment basics
- Added `BOARD_PROVIDER` presets: offline, local, DeepSeek local (Ollama/LM Studio,
  rules pick the tool, model only drafts), DeepSeek cloud API, and generic
  OpenAI-compatible cloud endpoints (https required off-loopback, redirects
  rejected, keys only from environment variables).
- Knowledge import now accepts reviewed `.csv` / `.tsv` / `.json` rows in
  addition to Markdown, with the same schema validation and preview default.
- Added Dockerfile and docker-compose, optional `BOARD_ACCESS_TOKEN` header
  auth for `/api/*`, configurable host/port/allowed-hosts, and provider
  details in `/api/status` (never the API key).
- README now carries the live CI badge and model-provider instructions;
  `docs/index.html` is a GitHub Pages landing page for the offline replay.

Evaluation fixtures and business rules are unchanged in this release.

## 2.0.0 — public demonstration edition
- Replaced company-specific catalog, references and evaluation questions with fictional samples.
- Added LSA / optional model embeddings, persistent SQLite vector storage and blended ranking.
- Added bounded tool dispatch, schema/argument checks, safe fallback and optional model-generated drafts.
- Added local event logging, manual feedback and evaluation reports.
- Added reproducible synthetic corpus, HTTP contract tests and cross-platform CI configuration.
- Added bilingual documentation, architecture, recorded backend replay and public demo assets.

The default route is offline. A real model integration and hosted production deployment have not been demonstrated.

