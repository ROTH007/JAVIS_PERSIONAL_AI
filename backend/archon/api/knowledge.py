"""Knowledge routes. Not implemented yet."""

from typing import NoReturn

from flask import Blueprint, abort

bp = Blueprint("knowledge", __name__, url_prefix="/knowledge")


@bp.route("", methods=["GET", "POST"])
def items() -> NoReturn:
    abort(501)


@bp.route("/<item_id>", methods=["GET", "PUT", "DELETE"])
def item(item_id: str) -> NoReturn:
    abort(501)
