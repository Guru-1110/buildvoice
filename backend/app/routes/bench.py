from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()
REPORT = Path(__file__).resolve().parents[2] / "eval" / "results.json"


class Measurement(BaseModel):
    condition: str
    clips: int
    wer: float
    accuracy: float
    latency_ms: float


class Report(BaseModel):
    measurements: list[Measurement]
    credit_cost: float | None = None


@router.get("/api/bench")
def report() -> Report:
    return (
        Report.model_validate_json(REPORT.read_text())
        if REPORT.is_file()
        else Report(measurements=[])
    )
