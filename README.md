# AI-based Data Analyst

FastAPI backend for uploading a CSV, inspecting its profile, and asking natural-language questions about grouped totals, trends and ranked categories. Groq selects from three allowlisted Pandas operations; no generated Python is executed.

## Run locally
```sh
python -m pip install -e ".[dev]"
uvicorn analyst.api.main:app --reload
python -m pytest
```

Set `GROQ_API_KEY` in an ignored `.env` file to enable question planning. Upload and profiling work without a key. Open http://127.0.0.1:8000/docs for interactive API documentation.

1. POST /upload with a multipart CSV file; record the returned data_uid.
2. GET /datasets/{data_uid}/profile.
3. POST /datasets/{data_uid}/analysis with JSON such as {"question":"total revenue by region"}.

Only column names and counts are sent to the model; the supplied question is also sent. Raw rows remain local. The output identifies the operation and arguments for review.

This is a local single-user prototype, not a hosted multi-tenant service. Dataset IDs are not authentication. Do not expose it publicly or use sensitive data before adding authentication, storage quotas, authorization and retention policies.

Open http://127.0.0.1:8000/ for the local dashboard. For a containerized local demo: `docker build -t csv-analyst .` then `docker run --rm -p 127.0.0.1:8000:8000 --env-file .env csv-analyst` (create an empty ignored `.env` for profiling without Groq). Uploaded data is ephemeral in this container unless you deliberately mount storage.
