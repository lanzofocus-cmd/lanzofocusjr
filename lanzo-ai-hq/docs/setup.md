# Setup

Requirements: Node 22+, npm.

```bash
cd lanzo-ai-hq
npm install
npm run dev          # http://localhost:3000
```

No environment variables are needed for Phase 1. Data is kept in `.data/hq.json`
(created on first request, seeded with the company and labelled DEMO records).

Checks:

```bash
npm run lint         # route typegen + TypeScript
npm test             # unit + integration tests (vitest)
npm run build && npm start &   # then:
npm run test:e2e     # Playwright browser test against http://localhost:3000 (HQ_URL to override)
```

The e2e test resets the local store at start and end. Point `HQ_DATA_FILE` at a scratch file if
you want to keep your own data while testing.

Environment variables for later phases are listed in `.env.example`.
