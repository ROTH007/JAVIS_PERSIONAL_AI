"""Speech endpoints. Audio is handled in memory and never saved."""

from flask import Blueprint, Response, abort, jsonify, request
from pydantic import BaseModel, Field, ValidationError

from archon.api.deps import services
from archon.core.contracts.errors import InvalidAudio, SpeechUnavailable
from archon.modules.voice import speakable, speech_parts

bp = Blueprint("voice", __name__, url_prefix="/voice")


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


def _requested_text() -> str:
    try:
        return SpeakRequest.model_validate(request.get_json(silent=True)).text
    except ValidationError:
        abort(400, 'body must be JSON: {"text": "..."}')


@bp.post("/parts")
def parts() -> Response:
    """The reply as short pieces to pass to /speak one at a time."""
    return jsonify(parts=speech_parts(_requested_text()))


@bp.post("/speak")
def speak() -> Response:
    text = speakable(_requested_text())
    if not text:
        return Response(status=204)
    try:
        wav = services().tts.synthesize(text)
    except SpeechUnavailable as exc:
        abort(503, str(exc))
    return Response(wav, mimetype="audio/wav", headers={"Cache-Control": "no-store"})


@bp.post("/transcribe")
def transcribe() -> Response:
    """Only turns audio into text. The client then sends that text through /chat as usual."""
    upload = request.files.get("audio")
    audio = upload.read() if upload else b""
    if not audio:
        abort(400, "send the recording as a form file named 'audio'")
    try:
        return jsonify(text=services().stt.transcribe(audio))
    except InvalidAudio as exc:
        abort(400, str(exc))
    except SpeechUnavailable as exc:
        abort(503, str(exc))
