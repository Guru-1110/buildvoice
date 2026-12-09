import subprocess

from .errors import DeskError

MAX_BYTES = 5_000_000


def wav_header(data: bytes) -> bool:
    return data.startswith(b"RIFF") and data[8:12] == b"WAVE"


def normalize_audio(data: bytes) -> bytes:
    if len(data) > MAX_BYTES:
        raise DeskError(413, "too_large", "Choose a recording under 5 MB.")
    mpeg = len(data) >= 2 and data[0] == 255 and data[1] & 0xE0 == 0xE0
    if not (wav_header(data) or data.startswith((b"OggS", b"ID3")) or mpeg):
        raise DeskError(415, "audio_type", "Choose a WAV, MP3 or Ogg recording.")
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostdin",
                "-protocol_whitelist",
                "pipe",
                "-i",
                "pipe:0",
                "-vn",
                "-t",
                "29.5",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "s16le",
                "pipe:1",
            ],
            input=data,
            capture_output=True,
            timeout=12,
            check=True,
        )
    except FileNotFoundError as exc:
        raise DeskError(503, "ffmpeg", "Audio conversion is unavailable.") from exc
    except (subprocess.SubprocessError, OSError) as exc:
        raise DeskError(
            422, "invalid_audio", "The recording could not be decoded."
        ) from exc
    if not result.stdout:
        raise DeskError(422, "empty_audio", "Record a voice note first.")
    import io
    import wave

    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", ""))
        wav.writeframes(result.stdout)
    return out.getvalue()
