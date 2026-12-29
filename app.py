"""Stateless, bounded public demo. The original local Groq API remains unchanged."""
import io
import json
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from starlette.concurrency import run_in_threadpool

from src.analyst.analysis.aggregate import group_by, time_trend, top_n
from src.analyst.analysis.profiler import profile_dataset

app = FastAPI(title="CSV Analyst — guided demo")
MAX_BYTES = 512 * 1024
MAX_ROWS = 5000
MAX_COLUMNS = 40
SAMPLE = b"date,region,revenue,orders\n2026-01-02,West,1200,12\n2026-01-10,North,900,9\n2026-02-02,West,1550,15\n2026-02-14,South,780,8\n2026-03-01,North,1300,13\n2026-03-15,South,1110,11\n"

async def read_frame(file: UploadFile | None):
    if file is None:
        content = SAMPLE
    else:
        try:
            if not (file.filename or "").lower().endswith(".csv"):
                raise HTTPException(400, "Choose a CSV file")
            content = await file.read(MAX_BYTES + 1)
        finally:
            await file.close()
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "CSV must be at most 512 KB")
    try:
        frame = await run_in_threadpool(pd.read_csv, io.BytesIO(content), nrows=MAX_ROWS + 1)
    except (ValueError, UnicodeError, OverflowError):
        raise HTTPException(400, "Invalid CSV")
    if frame.empty or len(frame) > MAX_ROWS or not 1 <= len(frame.columns) <= MAX_COLUMNS:
        raise HTTPException(422, "Use 1–5000 rows and 1–40 columns")
    if any(len(str(c)) > 100 for c in frame.columns):
        raise HTTPException(422, "Column names must be at most 100 characters")
    return frame

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard():
    return HTMLResponse(Path(__file__).with_name("demo.html").read_text(encoding="utf-8"),
                        headers={"Cache-Control": "no-store"})

@app.get("/demo/sample.csv", include_in_schema=False)
def sample_csv():
    return Response(SAMPLE, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=sample-sales.csv"})

@app.get("/health")
def health():
    return {"status": "ok", "mode": "stateless-guided-demo"}

@app.post("/demo/profile")
async def profile(file: UploadFile | None = File(None)):
    frame = await read_frame(file)
    data = await run_in_threadpool(profile_dataset, frame)
    # Exclude text statistics, which may repeat long cell values.
    data.pop("stats", None)
    data["numeric_columns"] = list(frame.select_dtypes(include="number").columns)
    data['missing_cells'] = int(frame.isna().sum().sum())
    data['duplicate_rows'] = int(frame.duplicated().sum())
    data['types'] = {str(col): str(dtype) for col, dtype in frame.dtypes.items()}
    return data

@app.post("/demo/analyze")
async def analyze(
    file: UploadFile | None = File(None),
    operation: Literal["group_by", "time_trend", "top_n"] = Form("group_by"),
    category: str = Form(..., max_length=100),
    value_column: str = Form(..., max_length=100),
    how: Literal["sum", "mean", "min", "max", "std", "count"] = Form("sum"),
    freq: Literal["D", "W", "M", "Q", "Y"] = Form("M"),
    n: int = Form(5, ge=1, le=30),
    direction: Literal["top", "bottom"] = Form("top"),
):
    frame = await read_frame(file)
    if category not in frame.columns or value_column not in frame.columns:
        raise HTTPException(422, "Choose columns in this CSV")
    if not pd.api.types.is_numeric_dtype(frame[value_column]):
        raise HTTPException(422, "Choose a numeric value column")
    if operation != "time_trend" and frame[category].nunique() > 100:
        raise HTTPException(422, "Choose a category with at most 100 unique values")
    try:
        if operation == "group_by":
            result = await run_in_threadpool(group_by, frame, category, value_column, how)
        elif operation == "top_n":
            result = await run_in_threadpool(top_n, frame, n, category, value_column, how, direction)
        else:
            result = await run_in_threadpool(time_trend, frame, category, value_column, how, freq)
            if len(result["result"]) > 100:
                raise HTTPException(422, "Choose a broader time period")
        safe = json.loads(pd.Series(result, dtype=object).to_json())
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise HTTPException(422, "Unable to analyze those columns; check their data")
    return {"operation": operation, "result": safe}
