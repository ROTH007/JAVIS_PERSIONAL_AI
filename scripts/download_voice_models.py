"""Download the speech models named in config/voice.yaml into models/ (one time, needs internet).

Usage, from the repository root:
    backend\\.venv\\Scripts\\python.exe scripts\\download_voice_models.py
    ... --whisper small.en     (also fetch another speech-to-text size)

The app itself never downloads anything: voice runs offline from these files.
"""

import argparse
import os
import shutil
import tempfile
from pathlib import Path

import yaml
from faster_whisper import download_model
from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
MODELS = Path(os.environ.get("ARCHON_MODELS_DIR") or ROOT / "models")
PIPER_REPO = "rhasspy/piper-voices"


def piper_files(voice: str) -> list[str]:
    """'en_GB-alan-medium' lives at en/en_GB/alan/medium/ in the voices repository."""
    locale, name, quality = voice.split("-")
    folder = f"{locale.split('_')[0]}/{locale}/{name}/{quality}"
    return [f"{folder}/{voice}.onnx", f"{folder}/{voice}.onnx.json", f"{folder}/MODEL_CARD"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whisper", action="append", default=[], help="extra Whisper size")
    args = parser.parse_args()
    config = yaml.safe_load((ROOT / "config" / "voice.yaml").read_text(encoding="utf-8"))

    voice = config["tts"]["voice"]
    piper_dir = MODELS / "piper"
    piper_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=piper_dir) as staging:
        for remote in piper_files(voice):
            fetched = Path(hf_hub_download(PIPER_REPO, remote, local_dir=staging))
            name = f"{voice}.MODEL_CARD" if fetched.name == "MODEL_CARD" else fetched.name
            shutil.move(fetched, piper_dir / name)
            print(f"piper: {name}")

    for size in [config["stt"]["model"], *args.whisper]:
        target = MODELS / "whisper" / size
        download_model(size, output_dir=str(target))
        print(f"whisper: {size} -> {target}")


if __name__ == "__main__":
    main()
