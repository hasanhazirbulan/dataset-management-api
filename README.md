# Dataset Management API

A local FastAPI service for inspecting CSV datasets before using them in data and machine learning workflows. Upload a CSV once, then use its dataset ID to profile columns, validate a data contract, or rank numeric vectors.

## Project retrospective

**Problem.** Repeated uploads and ad hoc checks make dataset preparation cumbersome.

**Engineering decision & trade-off.** Use durable dataset IDs, SQLite metadata/local CSV and layered API logic reusing utility functions.

**What changed / evidence.** One stored CSV can be profiled, validated and searched; documented integration tests cover HTTP and storage. No throughput benchmark.

**What I would do differently today.** Add auth, consistency recovery and multi-worker tests; benchmark increasing file sizes.


## What it does

| Operation | Endpoint |
|---|---|
| Upload a CSV as multipart field `file` | `POST /datasets` |
| List stored dataset metadata | `GET /datasets` |
| Get one dataset's metadata | `GET /datasets/{id}` |
| Profile columns and optionally inspect a target | `GET /datasets/{id}/profile` |
| Validate against a JSON data contract | `POST /datasets/{id}/validate` |
| Rank vectors by cosine similarity or Euclidean distance | `POST /datasets/{id}/search` |
| Delete a dataset | `DELETE /datasets/{id}` |
| Check process liveness | `GET /health` |

## Run locally

Use Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-api.txt
python -m uvicorn ai_engineering.api.main:app
```

Open the [interactive API docs](http://127.0.0.1:8000/docs), or upload the included synthetic vector dataset:

```bash
curl -i -F file=@examples/vectors.csv http://127.0.0.1:8000/datasets
```

The response includes a UUID and a `Location` header. Substitute that UUID in the commands below:

```bash
ID="<returned UUID>"
curl "http://127.0.0.1:8000/datasets/${ID}/profile"
curl -H 'Content-Type: application/json' \
  -d '{"query":[1,0],"k":2,"metric":"cosine"}' \
  "http://127.0.0.1:8000/datasets/${ID}/search"
```

For a validation example, upload [customers.csv](examples/customers.csv) and send [customers.schema.json](examples/customers.schema.json) to that dataset's `/validate` endpoint.

## Design

FastAPI routes validate HTTP inputs with Pydantic and delegate to the dataset service. SQLite stores metadata and the local filesystem stores CSV contents. The service coordinates writes across both stores. See [Architecture](ARCHITECTURE.md) for the storage and dependency boundaries.

The default storage directory is `.dataset-api/`. Set `DATASET_API_STORAGE` to use another directory. The demo is designed for local, single-worker use.

## Tests

```bash
python -m pip install -r requirements-test.txt
python -m pytest tests/api -q
```

The integration tests use temporary storage and exercise the HTTP API, SQLite metadata, CSV persistence, and dataset operations. GitHub Actions runs the same suite on pushes and pull requests.
