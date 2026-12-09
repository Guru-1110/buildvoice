# BuildVoice

A public trial for a Tamil building-materials shop. Select a fictional customer, type or record an order, review stock and credit, and explicitly confirm the offered quantities. Try `3 bags PPC cement and 2 rods 12 mm TMT steel` or `இரண்டு மூட்டை பிபிசி சிமெண்ட்`. Choose a grade when the desk asks for clarification.

![Desktop order desk](docs/order-desk.png)

## Local setup

Install Python 3.12, uv, Node 24 and FFmpeg on PATH. Copy `.env.example` to `.env` in the repository root. The default configuration uses local SQLite and enables typed orders.

In one terminal:

```sh
cd backend
uv sync --locked
uv run uvicorn app.main:app --port 8000
```

In another:

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The Stock Panel lists 25 sample materials. The five customer balances, prices and inventory are fictional. A confirmation updates this shared trial inventory. Double-submitting the same review returns the existing receipt. Quotes expire after 15 minutes.

## Deploy on Render

Use the root `render.yaml` from the main branch to create a static site and a free Docker API. Supply a Neon PostgreSQL connection string requiring TLS as the API's `DATABASE_URL`. Set `FRONTEND_ORIGIN` to the actual static-site HTTPS origin. The frontend receives only the public API hostname. Check `/api/health` and run a typed order on the deployed site. Free API instances sleep when idle and their filesystem is temporary. Keep orders and the speech-attempt counter in Neon. Keep independent PostgreSQL backups before using the system for a business.

## Speech and evaluation

Set `GNANI_API_KEY` in the backend secret settings and set `SPEECH_CALL_LIMIT` to a conservative total number of upstream attempts within your confirmed free allowance. The cap counts retries and persists across restarts. It is a request limit, and provider credit rates and the remaining balance must be checked in the Gnani dashboard. Keep automatic billing disabled for a free-only trial. Visitors can continue typing when the allowance runs out.

From `backend`, run:

```sh
uv run python -m scripts.probe_gnani eval/clips/ta-cement.wav --record-example cement
uv run python -m eval.run_bench
```

The probe spends live credits and saves genuine responses for this synthetic example. Inspect the generated assets before publishing them. Set `GNANI_MODE=replay` to use these recordings. The three bundled Tamil clips are offline eSpeak evaluation inputs. The benchmark compares clean and 10 dB noise conditions and records word error rate, exact parsed-order accuracy and mean transcription latency. Publish the generated `backend/eval/results.json` to update Noise Lab. Credit cost stays unmeasured until confirmed from billing. These synthetic clips do not establish accuracy for human speakers.

## Verification

From `backend`, run `uv run pytest -q`, `uv run ruff check app tests scripts eval` and `uv run mypy app eval scripts`. CI supplies an isolated PostgreSQL database in addition to SQLite. From `frontend`, run `npm test`, `npm run lint` and `npm run build`.

The browser walkthrough uses Chrome, reviews an ambiguous order, and confirms one sample bag on the selected trial database. With the API running, serve the build using `npm exec -- vite preview`, then run `node e2e/walkthrough.mjs`. Set `BUILDVOICE_URL` for another deployment and `WALKTHROUGH_DIR` for screenshot output.

## Privacy

Only the backend calls Gnani. Uploaded recordings are processed transiently. Transcript redaction covers Indian mobile and Aadhaar-like digit patterns before review. Confirmed orders store catalog items, quantities, prices, delivery labels and a sample customer identifier. The repository excludes local secrets, databases, visitor audio and generated caches. Keep GitHub repository visibility and provider credentials under the shop owner's control.
