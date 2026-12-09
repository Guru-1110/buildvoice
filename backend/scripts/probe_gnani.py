import argparse
import asyncio
import re
from pathlib import Path

from app.audio import normalize_audio
from app.config import settings
from app.db import connect, initialize
from app.gnani import speak, transcribe
from app.reply import compose
from app.seed import products
from app.tts_cache import digest, save
from app.validator import evaluate


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify STT/TTS using a synthetic Tamil order."
    )
    parser.add_argument("clip", type=Path)
    parser.add_argument(
        "--record-example",
        help="Save a consented synthetic fixture using this short slug.",
    )
    args = parser.parse_args()
    if not settings.gnani_api_key.get_secret_value() or settings.gnani_mode != "live":
        raise SystemExit("Set GNANI_API_KEY in the ignored .env and select live mode.")
    if args.record_example and not re.fullmatch(
        r"[a-z0-9-]{1,48}", args.record_example
    ):
        raise SystemExit("Choose a lowercase example slug.")
    engine = connect(settings.database_url.get_secret_value())
    initialize(engine)
    audio = normalize_audio(args.clip.read_bytes())
    transcript = await transcribe(audio, engine, settings)
    catalog = products()
    words = compose(evaluate(transcript, catalog, 5000000), catalog)
    spoken, _ = await speak(words, engine, settings)
    if args.record_example:
        folder = settings.fixture_dir
        save(folder / ("sample-" + args.record_example + ".wav"), audio)
        save(folder / (digest(audio) + ".txt"), transcript.encode())
        save(
            folder
            / (digest(("timbre-v3.0:Shivani:ta-IN:24000:" + words).encode()) + ".wav"),
            spoken,
        )
    print("Verified a real transcription and a WAV reply.")


if __name__ == "__main__":
    asyncio.run(main())
