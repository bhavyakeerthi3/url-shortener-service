# URL Shortener Service

A small, production-minded URL shortener built with Flask and SQLite. The project is intentionally scoped for an SDE-1 portfolio: clear API design, deterministic short-code generation, collision handling, analytics, tests, and a benchmark script.

## Why This Project Stands Out

- Deterministic Base62 short codes using SHA-256-derived hashes.
- Collision-safe writes with salted retry instead of silent overwrite/ignore behavior.
- Idempotent shortening: the same long URL returns the existing short code.
- Indexed SQLite lookups for fast redirects and simple local deployment.
- Click analytics for each redirect.
- Testable Flask app factory with isolated temporary databases.
- Pytest coverage for validation, redirects, analytics, idempotency, and collision retry.

## Architecture

```text
Client
  |
  v
Flask API
  |
  |-- POST /shorten ------> validate URL
  |                         reuse existing mapping
  |                         generate Base62 code
  |                         retry on collision
  |
  |-- GET /<short_code> --> indexed lookup
  |                         increment click count
  |                         302 redirect
  |
  |-- GET /stats/<code> -> return analytics
```

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/shorten` | Create or reuse a short URL |
| `GET` | `/<short_code>` | Redirect to the original URL |
| `GET` | `/stats/<short_code>` | Return click count and metadata |
| `GET` | `/health` | Health check |

### Shorten a URL

```bash
curl -X POST http://localhost:5000/shorten \
  -H "Content-Type: application/json" \
  -d "{\"long_url\":\"https://github.com/bhavyakeerthi3\"}"
```

Example response:

```json
{
  "short_code": "Bk3Wz9Q",
  "short_url": "http://localhost:5000/Bk3Wz9Q",
  "long_url": "https://github.com/bhavyakeerthi3",
  "reused": false
}
```

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The server starts at `http://localhost:5000`.

## Run Tests

```bash
pytest
```

## Run Benchmarks

Start the API in one terminal:

```bash
python app.py
```

Run the benchmark in another terminal:

```bash
python benchmark.py
```

## Design Tradeoffs

- SQLite keeps the project easy to run locally. For production, the database layer can be swapped for PostgreSQL or DynamoDB without changing API behavior.
- Short codes are deterministic for repeatability and idempotency. Collision retry adds safety when two URLs hash to the same code.
- The redirect path increments analytics in the same request. At higher scale, this could move to an async queue or write-behind worker.

## Resume Bullets

- Built a Flask URL-shortening service with Base62 short-code generation, indexed SQLite persistence, redirect analytics, and REST endpoints for create/read/stat workflows.
- Added collision-safe code allocation with salted retry and idempotent URL reuse to prevent duplicate records and stale redirects.
- Wrote pytest coverage for URL validation, redirects, click-count updates, idempotency, and forced collision scenarios using isolated test databases.

## Future Improvements

- Add Redis caching for hot short codes.
- Add rate limiting and abuse prevention.
- Add URL expiry and soft deletes.
- Containerize with Docker and add CI.
- Move analytics writes to an async event pipeline.
