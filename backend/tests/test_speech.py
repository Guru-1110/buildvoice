import io
import wave
from pathlib import Path

import httpx
import pytest
import respx
from pydantic import SecretStr

from app.audio import normalize_audio
from app.config import Settings
from app.db import connect, initialize
from app.errors import DeskError
from app.gnani import BASE, speak, transcribe
from app.tts_cache import digest


def sample(seconds: int = 1) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", ""))
        wav.writeframes(bytes(32000 * seconds))
    return buf.getvalue()


def test_ffmpeg_trims() -> None:
    with wave.open(io.BytesIO(normalize_audio(sample(33)))) as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getnframes()) == (
            1,
            16000,
            472000,
        )


@pytest.mark.asyncio
async def test_real_client_contract_and_budget(tmp_path: Path) -> None:
    cfg = Settings(
        database_url=SecretStr("sqlite:///" + str(tmp_path / "q.db")),
        cache_dir=tmp_path,
        gnani_api_key=SecretStr("unit-test-only"),
        speech_call_limit=3,
    )
    engine = connect(cfg.database_url.get_secret_value())
    initialize(engine)
    with respx.mock(assert_all_called=True) as mock:
        stt = mock.post(BASE + "/stt/v3").mock(
            side_effect=[
                httpx.Response(503),
                httpx.Response(200, json={"transcript": "2 bags PPC cement"}),
            ]
        )
        tts = mock.post(BASE + "/api/v1/tts/inference").mock(
            return_value=httpx.Response(200, content=sample())
        )
        assert await transcribe(sample(), engine, cfg) == "2 bags PPC cement"
        assert stt.calls.last.request.headers["X-API-Key-ID"] == "unit-test-only"
        assert await speak("வணக்கம்", engine, cfg) == (sample(), "live")
        assert await speak("வணக்கம்", engine, cfg) == (sample(), "live")
        assert len(tts.calls) == 1
        with pytest.raises(DeskError, match="allowance"):
            await transcribe(sample(), engine, cfg)
    cfg.gnani_mode = "replay"
    cfg.fixture_dir = tmp_path
    with pytest.raises(DeskError, match="recorded"):
        await transcribe(sample(), engine, cfg)
    (tmp_path / (digest(sample()) + ".txt")).write_text("2 bags PPC cement")
    assert await transcribe(sample(), engine, cfg) == "2 bags PPC cement"
