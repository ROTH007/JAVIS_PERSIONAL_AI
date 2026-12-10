"""Approvals routes. Not implemented yet."""

from typing import NoReturn

from flask import Blueprint, abort

bp = Blueprint("approvals", __name__, url_prefix="/approvals")


@bp.get("")
def pending() -> NoReturn:
    abort(501)


@bp.post("/<approval_id>/<any(approve, reject):decision>")
def decide(approval_id: str, decision: str) -> NoReturn:
    abort(501)
