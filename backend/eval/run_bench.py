import asyncio
import csv
from pathlib import Path
from time import perf_counter

from jiwer import wer

from app.audio import normalize_audio
from app.config import settings
from app.db import connect, initialize
from app.gnani import transcribe
from app.parser import parse
from app.routes.bench import Measurement, Report
from app.seed import products

from .noise import with_noise

DIRECTORY = Path(__file__).parent


async def main() -> None:
    if settings.gnani_mode != "live" or not settings.gnani_api_key.get_secret_value():
        raise SystemExit("Configure live Gnani credentials to measure speech.")
    with (DIRECTORY / "labels.csv").open(encoding="utf-8") as f:
        labels = list(csv.DictReader(f))
    if not labels:
        raise SystemExit(
            "Add labeled synthetic order recordings to eval/clips and labels.csv."
        )
    engine = connect(settings.database_url.get_secret_value())
    initialize(engine)
    catalog = products()
    rows = []
    for condition in ("clean", "10 dB noise"):
        references, results = [], []
        correct = 0
        latency = 0.0
        for row in labels:
            audio = normalize_audio((DIRECTORY / "clips" / row["file"]).read_bytes())
            if condition != "clean":
                audio = with_noise(audio, 10)
            start = perf_counter()
            transcript = await transcribe(audio, engine, settings)
            latency += (perf_counter() - start) * 1000
            references.append(row["reference"])
            results.append(transcript)
            item = parse(transcript, catalog)
            correct += int(
                not item.problem
                and item.product is not None
                and item.product.sku == row["sku"]
                and item.quantity == round(float(row["quantity"]) * 1000)
                and item.unit == row["unit"]
            )
        rows.append(
            Measurement(
                condition=condition,
                clips=len(labels),
                wer=float(wer(references, results)),
                accuracy=correct / len(labels),
                latency_ms=latency / len(labels),
            )
        )
    (DIRECTORY / "results.json").write_text(
        Report(measurements=rows).model_dump_json(indent=2)
    )


if __name__ == "__main__":
    asyncio.run(main())
