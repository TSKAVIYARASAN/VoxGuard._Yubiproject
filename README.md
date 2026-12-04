# VoxGuard: AI Voice Agent Safety and Compliance Monitoring

Audits voice-agent call transcripts, detects violations, masks personal data, raises alerts and produces reports.

## Run (one command)

Requires Docker Desktop and internet access for the first build.

```
docker compose up --build
```

- Dashboard: http://localhost:8000
- API description (OpenAPI JSON): http://localhost:8000/openapi.json
- Health: http://localhost:8000/health

Sample calls are loaded automatically by the `seed` service. For real use, copy `.env.example` to `.env` and change the secrets.

Tests inside Docker: `docker compose run --rm --no-deps app python -m pytest -q -p no:cacheprovider`

Reset all data: `docker compose down -v`

## Run without Docker (Windows PowerShell, Python 3.13, Node 22; uses SQLite)

```
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd frontend; npm install; npm run build; cd ..
python scripts/serve.py
```

In a second terminal: `python scripts/seed.py`, `python -m pytest`, `python scripts/loadtest.py --total 1000`.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | /api/calls | Audit a call (201 new, 200 identical repeat, 409 changed repeat) |
| POST | /api/calls/batch | Audit up to 100 calls |
| GET | /api/calls | Search: q, status, risk, limit, offset |
| GET | /api/calls/{id} | One audit |
| GET | /api/calls/{id}/report | Download Markdown report |
| GET | /api/analytics | Dashboard statistics |

## Layout

- `src/voxguard/`: engine (pii, policy, classifier, risk, invariants, pipeline), storage, API
- `frontend/`: React dashboard
- `tests/`: unit, edge-case, invariant, concurrency and HTTP tests
- `data/`: synthetic and public training data, plus a separate evaluation set
- `scripts/`: serve, seed, load test, data generation
- `docs/`: architecture and viva preparation

## Public training data

The training pipeline optionally adds a curated subset of [BANKING77](https://huggingface.co/datasets/PolyAI/banking77),
licensed under CC BY 4.0. The subset contains only legitimate customer-service intents
mapped to VoxGuard's `SAFE` label. Unsafe and PII-specific categories are not inferred
from unrelated public labels.

Refresh the public subset and regenerate the combined training file with:

```bash
python scripts/add_public_data.py
python scripts/make_data.py
```
