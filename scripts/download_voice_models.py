"""Download the speech models named in config/voice.yaml into models/ (one time, needs internet).

Usage, from the repository root:
    backend\\.venv\\Scripts\\python.exe scripts\\download_voice_models.py
    ... --whisper small.en     (also fetch another speech-to-text size)

The app itself never downloads anything: voice runs offline from these files.
"""

import argparse
import hashlib
import os
import shutil
import tempfile
from pathlib import Path

import httpx
import yaml
from faster_whisper import download_model
from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
MODELS = Path(os.environ.get("ARCHON_MODELS_DIR") or ROOT / "models")
PIPER_REPO = "rhasspy/piper-voices"
KOKORO_RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
# SHA-256 of the files this app was tested with.
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def piper_files(voice: str) -> list[str]:
    """'en_GB-alan-medium' lives at en/en_GB/alan/medium/ in the voices repository."""
    locale, name, quality = voice.split("-")
    folder = f"{locale.split('_')[0]}/{locale}/{name}/{quality}"
    return [f"{folder}/{voice}.onnx", f"{folder}/{voice}.onnx.json", f"{folder}/MODEL_CARD"]


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def fetch_kokoro() -> None:
    folder = MODELS / "kokoro"
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in KOKORO_FILES.items():
        target = folder / name
        if not (target.is_file() and sha256(target) == expected):
            partial = folder / f"{name}.part"
            with httpx.stream("GET", f"{KOKORO_RELEASE}/{name}", follow_redirects=True) as reply:
                reply.raise_for_status()
                with partial.open("wb") as handle:
                    for chunk in reply.iter_bytes():
                        handle.write(chunk)
            if sha256(partial) != expected:
                partial.unlink()
                raise SystemExit(f"{name}: checksum does not match, not installed")
            partial.replace(target)
        print(f"kokoro: {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whisper", action="append", default=[], help="extra Whisper size")
    args = parser.parse_args()
    config = yaml.safe_load((ROOT / "config" / "voice.yaml").read_text(encoding="utf-8"))

    fetch_kokoro()

    voice = config["tts"]["piper"]["voice"]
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
