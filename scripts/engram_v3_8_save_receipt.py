#!/usr/bin/env python3
"""Normalize exact Engram v3.8.0 save and save-result HTTP responses.

This module is transport-independent and never starts or contacts Engram.
"""

from __future__ import annotations

import json
from dataclasses import dataclass


MAX_RESPONSE_BYTES = 16_384


class ReceiptError(ValueError):
    """The response is outside the reviewed v3.8.0 receipt contract."""


@dataclass(frozen=True)
class SaveReceipt:
    state: str
    observation_id: int | None
    retry_allowed: bool


def _reject_constant(value: str) -> None:
    raise ReceiptError(f"non-finite JSON value: {value}")


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ReceiptError(f"duplicate field: {key}")
        value[key] = item
    return value


def _decode(body: bytes) -> dict[str, object]:
    if not body or len(body) > MAX_RESPONSE_BYTES:
        raise ReceiptError("response size is outside the reviewed boundary")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ReceiptError("response is not UTF-8") from error
    try:
        value = json.loads(text, object_pairs_hook=_object, parse_constant=_reject_constant)
    except json.JSONDecodeError as error:
        raise ReceiptError("response is not one JSON value") from error
    if not isinstance(value, dict):
        raise ReceiptError("response root must be an object")
    return value


def _positive_id(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ReceiptError("observation id must be a positive integer")
    return value


def normalize_save(status: int, body: bytes) -> SaveReceipt:
    """Normalize POST /observations after the HTTP exchange completed."""
    value = _decode(body)
    if status == 201 and set(value) == {"id", "status"} and value["status"] == "saved":
        return SaveReceipt("committed", _positive_id(value["id"]), False)
    # Every non-success after a mutation request is uncertain to this bounded
    # layer, so automatic retry stays disabled.
    return SaveReceipt("unavailable", None, False)


def normalize_save_result(status: int, body: bytes) -> SaveReceipt:
    """Normalize GET /observations/save-result for the original operation ID."""
    value = _decode(body)
    if status == 200 and set(value) == {"id", "status"} and value["status"] == "committed":
        return SaveReceipt("committed", _positive_id(value["id"]), False)
    if (
        status == 404
        and set(value) == {"error", "code"}
        and isinstance(value["error"], str)
        and value["error"]
        and value["code"] == "observation_save_result_not_found"
    ):
        return SaveReceipt("pending", None, False)
    if status == 410 and set(value) == {"error"} and isinstance(value["error"], str) and value["error"]:
        return SaveReceipt("expired", None, False)
    return SaveReceipt("unavailable", None, False)
