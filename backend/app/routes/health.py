from fastapi import APIRouter, Request

from ..config import Settings
from ..db import DeskState, transaction
from ..schemas import Health

router = APIRouter()


@router.get("/api/health")
def health(request: Request) -> Health:
    cfg: Settings = request.app.state.settings
    with transaction(request.app.state.engine) as session:
        state = session.get(DeskState, 1)
        enabled = bool(
            cfg.gnani_api_key.get_secret_value()
            and state
            and state.speech_calls < cfg.speech_call_limit
        )
    examples = sorted(path.stem for path in cfg.fixture_dir.glob("sample-*.wav"))
    return Health(
        status="ready",
        speech="replay"
        if cfg.gnani_mode == "replay"
        else "live"
        if enabled
        else "unavailable",
        examples=examples,
    )
