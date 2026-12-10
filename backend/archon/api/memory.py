"""Memory routes. Not implemented yet."""

from typing import NoReturn

from flask import Blueprint, abort

bp = Blueprint("memory", __name__, url_prefix="/memory")


@bp.route("", methods=["GET", "POST"])
def items() -> NoReturn:
    abort(501)


@bp.route("/<item_id>", methods=["GET", "DELETE"])
def item(item_id: str) -> NoReturn:
    abort(501)
