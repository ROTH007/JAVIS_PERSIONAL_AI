"""Audit routes. Not implemented yet."""

from typing import NoReturn

from flask import Blueprint, abort

bp = Blueprint("audit", __name__, url_prefix="/audit")


@bp.get("")
def entries() -> NoReturn:
    abort(501)
