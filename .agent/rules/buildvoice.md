# .agent/rules/buildvoice.md (workspace rules, always on)

## Product context

BuildVoice: a web app where a contractor's Tamil/Tanglish voice note becomes a stock- and credit-validated order, and the shop replies in spoken Tamil. If stock is short or credit is exceeded it speaks a counter-offer. It never guesses on unclear input. Nothing is saved until the user confirms. All data is synthetic. This is a challenge entry (Gnani AI, deadline 10 Nov 2026 11:59 PM IST), so every number shown or reported must be measured, never invented.

## Tech stack (pin exact versions in lockfiles; the versions below are minimums, verify on the registry)

- Backend: Python 3.12, FastAPI 0.115+, Uvicorn 0.30+, Pydantic 2.9+ (and pydantic-settings), SQLAlchemy 2.0+ on SQLite (WAL mode), httpx 0.27+, tenacity 9+, rapidfuzz 3.9+, jiwer 3.0+, ffmpeg (system binary), pytest 8+, pytest-asyncio, respx, ruff, mypy.
- Optional libs only if they install cleanly: indic-numtowords (Tamil integer to words), tamil-tokenizer (Unicode normalisation). Otherwise hand-write the equivalent. Do NOT use pynini or indic-text-normalization.
- Frontend: React 18.3+, TypeScript 5.5+, Vite 5.4+, Tailwind CSS 3.4+, Vitest, React Testing Library, ESLint, Prettier.
- Hosting: Render (Docker web service, because ffmpeg is needed) for the backend; Vercel for the frontend. Local run must also work.
- Gnani APIs only (Prisma STT, Timbre TTS) via REST at api.vachana.ai. Auth header X-API-Key-ID (verify against the live docs).

## Forbidden (never build, never suggest in code)

Voice cloning, WhatsApp .ogg replies, GST/PDF invoices, user accounts or roles, payments, real phone calls, Evon hosting, multi-tenancy, Gnani Agent Builder (prohibited by the challenge), any external LLM (OpenAI, Claude, Gemini, etc.) in the parsing, validation or reply path. The parser is deterministic rules code.

## Hard constraints

- No placeholders, TODO stubs, "rest of code here", pseudo-code or dummy return values. Every file is complete and runnable.
- No invented features. Anything beyond the kickoff prompt's feature list must be labelled OPTIONAL ENHANCEMENT and not built unless I approve.
- Never hardcode secrets. Read GNANI_API_KEY and other config from environment variables via a single Settings class. Keep .env in .gitignore, commit .env.example. Never print, log or return the key. The key must never reach frontend code or any API response.
- Validate all input: Pydantic models on every endpoint; for uploads check magic bytes (RIFF/WAVE, OggS, ID3/MPEG frame sync), reject files over 5 MB, and trim audio to 29.5 s.
- Handle errors explicitly: typed exceptions, JSON error body {"error": {"code", "message"}}, correct HTTP status codes, no bare except, no swallowed errors. Gnani failures return a clear message to the UI and never produce a fake result.
- All Gnani calls go through one global asyncio.Semaphore(1) (Gnani allows one active STT request per key) with exponential backoff (tenacity) on HTTP 429, 503, 504 and network timeouts, plus a per-request timeout.
- Never convert units without an explicit rule in the catalog. Never auto-resolve an ambiguous SKU: set UNCLEAR and ask.
- A line is OK only when SKU, unit, quantity, stock and credit all pass. Nothing is saved without an explicit confirm call.
- Redact 10-digit Indian mobile numbers and 12-digit Aadhaar-like numbers from transcripts before storing or displaying.
- Report only measured results (WER, accuracy, latency, credit cost). Never invent percentages. If a measurement has not been run, show "not measured".
- GNANI_MODE=replay serves previously recorded real API responses and must show a visible REPLAY badge in the UI and API responses. There is no silent mock mode. Unit tests mock HTTP with respx and recorded fixtures.

## Conventions

- Backend: snake_case for modules, functions and variables; PascalCase for classes; type hints everywhere; one responsibility per module; pure functions in parser, normalize, matcher, validator and reply (no I/O) so they are unit-testable. Log with the stdlib logging module in structured form, with no secrets or raw PII.
- Frontend: PascalCase components, camelCase functions, one component per file, API access only through src/api/client.ts, shared types in src/types.ts, no `any`.
- Commits or checkpoints per task. Comments explain "why", not "what".

## Folder structure (do not deviate without telling me)

buildvoice/
.agent/rules/buildvoice.md
.env.example
README.md
docker-compose.yml (optional local convenience)
render.yaml
backend/
Dockerfile
pyproject.toml (or requirements.txt + requirements-dev.txt)
app/
main.py (FastAPI app, lifespan seeding, CORS, rate limits)
config.py (Settings)
db.py (engine, session, models, WAL)
schemas.py (Pydantic request/response models)
seed.py (25 SKUs, 5 customers, benchmark fixture load)
gnani.py (Prisma + Timbre clients, semaphore, backoff, replay mode)
audio.py (magic-byte check, ffmpeg 16 kHz mono WAV, 29.5 s trim)
normalize.py (Unicode, digits, Tamil/English/romanised number words, fractions)
parser.py (clause split, dimension masking, quantity/unit/date extraction)
matcher.py (multi-stage SKU matching with modifier lock)
validator.py (stock, credit, status per line)
negotiate.py (counter-offer generation)
reply.py (Tamil templates, number verbalisation, pauses, TTS tags)
tts_cache.py (SHA-256 disk cache)
privacy.py (PII redaction)
routes/ order.py, stock.py, bench.py, health.py
eval/ clips/, labels.csv, noise.py, run_bench.py, fixtures/, report.md
scripts/probe_gnani.py
tests/
frontend/
src/ api/client.ts, types.ts, components/, pages/ (OrderDesk, StockPanel, NoiseLab)
vercel.json, .env.example

## Verification rules (mandatory before marking ANY task complete)

1. Run the code: start the backend and/or frontend and confirm it boots without errors.
2. Run the relevant tests (pytest, vitest) and fix every failure. Never delete or weaken a test to make it pass.
3. Run ruff, mypy and ESLint and fix findings.
4. For UI work, open the app in the browser, exercise the feature and capture a screenshot for the walkthrough artifact.
5. For anything involving Gnani, run scripts/probe_gnani.py or an equivalent real call when the key exists. If the key is missing, stop and ask me to fill .env instead of faking results.
6. In your report, state what you ran, what passed and what you could not verify.
7. If a requirement conflicts with another or is technically unwise, stop, flag it and propose an alternative. Do not silently change it.
