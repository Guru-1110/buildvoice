import re

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from ..audio import MAX_BYTES, normalize_audio
from ..db import transaction
from ..errors import DeskError
from ..gnani import recorded, speak, transcribe
from ..privacy import redact
from ..schemas import Ticket, Transcript
from ..signing import current, verify
from ..tts_cache import digest
from .order import key

router = APIRouter(prefix="/api/voice")


@router.post("/transcribe")
async def transcription(request: Request) -> Transcript:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise DeskError(413, "too_large", "Choose a recording under 5 MB.")
        body.extend(chunk)
    audio = await run_in_threadpool(normalize_audio, bytes(body))
    cfg = request.app.state.settings
    return Transcript(
        text=await transcribe(audio, request.app.state.engine, cfg), mode=cfg.gnani_mode
    )


@router.post("/reply")
async def reply(ticket: Ticket, request: Request) -> Response:
    engine = request.app.state.engine
    with transaction(engine) as session:
        quote = verify(ticket.token, key(session))
    current(quote)
    data, mode = await speak(quote.reply, engine, request.app.state.settings)
    return Response(data, media_type="audio/wav", headers={"X-Speech-Mode": mode})


@router.get("/examples/{name}")
def example(name: str, request: Request) -> Transcript:
    if not re.fullmatch(r"sample-[a-z0-9-]{1,48}", name):
        raise DeskError(404, "example", "Unknown example.")
    directory = request.app.state.settings.fixture_dir
    audio = recorded(directory / (name + ".wav"))
    return Transcript(
        text=redact(recorded(directory / (digest(audio) + ".txt")).decode()),
        mode="replay",
    )
