import io
import json
import pandas as pd
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from analyst.data.storage import save_upload, load_dataset
from analyst.analysis.profiler import profile_dataset
from analyst.analysis.aggregate import group_by, time_trend, top_n
from analyst.core.config import settings
from analyst.llm.planner import plan
from analyst.llm.tools import TOOLS

router = APIRouter()
OPERATIONS = {"group_by": group_by, "time_trend": time_trend, "top_n": top_n}
ARGUMENTS = {tool["function"]["name"]: set(tool["function"]["parameters"]["required"]) for tool in TOOLS}

class AnalysisRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

def dataset_or_404(data_uid):
    try:
        return load_dataset(data_uid)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Dataset not found")

@router.post("/upload")
async def upload(file: UploadFile = File(...), label: str | None = None):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File too large")
    try:
        frame = await run_in_threadpool(pd.read_csv, io.BytesIO(content))
        if not len(frame.columns) or frame.empty:
            raise ValueError("CSV must contain columns and rows")
    except (ValueError, UnicodeError):
        raise HTTPException(status_code=400, detail="Invalid or empty CSV")
    try:
        data_uid = await run_in_threadpool(save_upload, content, label)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    return {"data_uid": data_uid}

@router.get("/datasets/{data_uid}/profile")
def get_profile(data_uid: str):
    return profile_dataset(dataset_or_404(data_uid))

@router.post("/datasets/{data_uid}/analysis")
def analyze(data_uid: str, request: AnalysisRequest):
    frame = dataset_or_404(data_uid)
    if not settings.groq_api_key:
        raise HTTPException(status_code=503, detail="Question planning is not configured")
    # Only send schema and summary statistics, never raw rows.
    # Textual describe() values can expose raw cell contents, so omit stats.
    profile = profile_dataset(frame)
    profile.pop("stats", None)
    try:
        proposal = plan(request.question, profile)
        name, arguments = proposal["function"], proposal["arguments"]
        if name not in OPERATIONS or not isinstance(arguments, dict) or set(arguments) != ARGUMENTS[name]:
            raise ValueError("Invalid tool arguments")
        result = OPERATIONS[name](frame, **arguments)
        # Pandas values can contain NaN or non-native numeric scalar types.
        safe = json.loads(pd.Series(result, dtype=object).to_json())
        return {"operation": name, "arguments": arguments, "result": safe}
    except (ValueError, TypeError, KeyError, AttributeError):
        raise HTTPException(status_code=422, detail="Unable to map question to a valid analysis")
    except Exception:
        raise HTTPException(status_code=502, detail="Analysis provider unavailable")
