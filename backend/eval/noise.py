import array
import io
import math
import random
import wave


def with_noise(wav: bytes, snr_db: float) -> bytes:
    with wave.open(io.BytesIO(wav)) as source:
        pcm = array.array("h", source.readframes(source.getnframes()))
        params = source.getparams()
    rms = math.sqrt(sum(x * x for x in pcm) / max(1, len(pcm)))
    rng = random.Random(42)
    noise = rms / (10 ** (snr_db / 20))
    samples = array.array(
        "h", (max(-32768, min(32767, round(s + rng.gauss(0, noise)))) for s in pcm)
    )
    result = io.BytesIO()
    with wave.open(result, "wb") as out:
        out.setparams(params)
        out.writeframes(samples.tobytes())
    return result.getvalue()
