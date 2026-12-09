import asyncio
from pathlib import Path
from typing import Literal

import httpx
from sqlalchemy import update
from sqlalchemy.engine import Engine
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .audio import wav_header
from .config import Settings
from .db import DeskState, transaction
from .errors import DeskError
from .privacy import redact
from .tts_cache import digest, save

gate = asyncio.Semaphore(1)
BASE = "https://api.vachana.ai"


class TemporaryError(Exception):
    pass


def reserve(engine: Engine, settings: Settings) -> None:
    with transaction(engine, write=True) as session:
        reserved = session.execute(
            update(DeskState)
            .where(
                DeskState.id == 1, DeskState.speech_calls < settings.speech_call_limit
            )
            .values(speech_calls=DeskState.speech_calls + 1)
            .returning(DeskState.id)
        ).scalar()
        if reserved is None:
            raise DeskError(
                429,
                "speech_budget",
                "The free speech allowance is used. Type your order.",
            )


def recorded(path: Path) -> bytes:
    if not path.is_file():
        raise DeskError(
            404, "replay_missing", "There is no recorded example for this input."
        )
    return path.read_bytes()


async def call(
    engine: Engine,
    cfg: Settings,
    path: str,
    *,
    audio: bytes | None = None,
    words: str = "",
) -> httpx.Response:
    if not cfg.gnani_api_key.get_secret_value():
        raise DeskError(503, "speech_off", "Voice is unavailable. Type your order.")
    try:
        async with httpx.AsyncClient(
            base_url=BASE,
            timeout=20,
            headers={"X-API-Key-ID": cfg.gnani_api_key.get_secret_value()},
        ) as client:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(3),
                wait=wait_exponential(max=4),
                retry=retry_if_exception_type((TemporaryError, httpx.TimeoutException)),
                reraise=True,
            ):
                with attempt:
                    reserve(engine, cfg)
                    if audio is not None:
                        response = await client.post(
                            path,
                            files={"audio_file": ("clip.wav", audio, "audio/wav")},
                            data={
                                "model": "prisma-v3.0",
                                "language_code": "ta-IN",
                                "format": "codemix",
                            },
                        )
                    else:
                        response = await client.post(
                            path,
                            json={
                                "model": "timbre-v3.0",
                                "voice": "Shivani",
                                "language": "ta-IN",
                                "text": words,
                                "audio_config": {
                                    "sample_rate": 24000,
                                    "container": "wav",
                                },
                            },
                        )
                    if response.status_code in (429, 503, 504):
                        raise TemporaryError()
                    if not response.is_success:
                        raise DeskError(
                            503,
                            "speech_provider",
                            "Gnani could not process this request. Try typed entry.",
                        )
                    return response
    except (httpx.RequestError, TemporaryError) as exc:
        raise DeskError(
            503,
            "speech_busy",
            "Speech is temporarily unavailable. Try again or type your order.",
        ) from exc
    raise DeskError(503, "speech_busy", "Speech is unavailable.")


async def transcribe(audio: bytes, engine: Engine, cfg: Settings) -> str:
    if cfg.gnani_mode == "replay":
        return redact(recorded(cfg.fixture_dir / (digest(audio) + ".txt")).decode())
    async with gate:
        response = await call(engine, cfg, "/stt/v3", audio=audio)
    try:
        result = response.json()
        if (
            not isinstance(result, dict)
            or result.get("truncated")
            or result.get("success") is False
        ):
            raise ValueError()
        text = result["transcript"]
        if not isinstance(text, str) or not text.strip() or len(text) > 1000:
            raise ValueError()
        return redact(text.strip())
    except (ValueError, KeyError, TypeError) as exc:
        raise DeskError(
            422, "unclear_audio", "Record a shorter, clearer note or type the order."
        ) from exc


async def speak(
    words: str, engine: Engine, cfg: Settings
) -> tuple[bytes, Literal["live", "replay"]]:
    filename = digest(("timbre-v3.0:Shivani:ta-IN:24000:" + words).encode()) + ".wav"
    if cfg.gnani_mode == "replay":
        return recorded(cfg.fixture_dir / filename), "replay"
    cached = cfg.cache_dir / filename
    async with gate:
        if cached.is_file():
            return cached.read_bytes(), "live"
        reply = await call(engine, cfg, "/api/v1/tts/inference", words=words)
        if not wav_header(reply.content):
            raise DeskError(
                502, "speech_format", "The speech provider returned invalid audio."
            )
        save(cached, reply.content)
        return reply.content, "live"
