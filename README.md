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

## Vercel portfolio demo

Import this repository at the root with the FastAPI preset (Python 3.12). The root `app.py` serves a separate stateless guided demo with sample data, CSV profiling, grouped totals, time trends and ranked categories using the original Pandas functions. Use `uvicorn app:app` locally. No environment variables, Groq key, database or object storage are needed. CSVs are bounded to 512 KB, 5000 rows and 40 columns and are not saved. The public demo has no dataset-ID routes and does not call an LLM. The original local Groq workflow remains as documented above. Do not submit confidential data; public compute usage is subject to hosting quotas.

### DataLens showcase

The hosted UI automatically profiles the sample and runs a grouped analysis. Upload a CSV, review missing and duplicate values, switch between grouped, trend and ranked calculations, view a result chart, and download the results. The guided hosted workflow does not call an LLM.
