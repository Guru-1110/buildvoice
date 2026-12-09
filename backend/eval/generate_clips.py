"""Regenerate the three synthetic evaluation inputs with offline eSpeak NG."""

import csv
import ctypes as ffi
import os
import wave
from pathlib import Path

DIRECTORY = Path(__file__).parent
CLIPS = [
    ("ta-cement.wav", "இரண்டு மூட்டை பிபிசி சிமெண்ட்", "CEM-PPC", 2, "bag"),
    ("ta-sand.wav", "அரை லோடு எம் சாண்ட்", "AGG-MS", 0.5, "load"),
    ("ta-brick.wav", "பத்து எண்ணிக்கை செங்கல்", "BRK-RED", 10, "piece"),
]


def main() -> None:
    import espeakng_loader as loader  # type: ignore[import-not-found]

    library = ffi.CDLL(str(loader.get_library_path()))
    rate = library.espeak_Initialize(
        2, 0, os.fsencode(Path(loader.get_data_path()).parent), 0
    )
    if rate <= 0 or library.espeak_SetVoiceByName(b"ta") != 0:
        raise RuntimeError("The offline Tamil voice could not be loaded.")
    samples = bytearray()
    callback_type = ffi.CFUNCTYPE(ffi.c_int, ffi.c_void_p, ffi.c_int, ffi.c_void_p)

    def collect(buffer: int, count: int, _events: int) -> int:
        if buffer and count:
            samples.extend(ffi.string_at(buffer, count * 2))
        return 0

    callback = callback_type(collect)
    library.espeak_SetSynthCallback(callback)
    target = DIRECTORY / "clips"
    target.mkdir(exist_ok=True)
    for name, reference, *_ in CLIPS:
        samples.clear()
        text = reference.encode("utf-8") + b"\x00"
        if (
            library.espeak_Synth(text, ffi.c_size_t(len(text)), 0, 1, 0, 1, None, None)
            != 0
            or not samples
        ):
            raise RuntimeError("Could not synthesize the benchmark input.")
        with wave.open(str(target / name), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", ""))
            wav.writeframes(samples)
    library.espeak_Terminate()
    with (DIRECTORY / "labels.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["file", "reference", "sku", "quantity", "unit"])
        writer.writerows(CLIPS)


if __name__ == "__main__":
    main()
