"""Transport-free bus, inbox, wake, and helper record utilities."""

import json
import re


MAX_MESSAGE_BYTES = 64_000
HANDOFF_SCHEMA = "codex-ops.handoff.v1"
THREAD = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class PayloadCapture(bytearray):
    """Bound bytes read in chunks from an already verified message."""

    def __init__(self, limit=MAX_MESSAGE_BYTES):
        super().__init__()
        self.limit = limit

    def extend(self, chunk):
        if len(self) + len(chunk) > self.limit:
            raise ValueError("payload_too_large")
        super().extend(chunk)


def encode_envelope(envelope):
    """Encode canonical JSON without treating the envelope as authority."""
    return json.dumps(envelope, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":"))


def _nonnegative(value):
    return type(value) is int and value >= 0


def inbox_pending(headers, at_ms):
    """Check a supplied inventory, without opening messages or claiming them."""
    if type(headers) not in (tuple, list) or not _nonnegative(at_ms):
        raise ValueError("inbox header inventory")
    pending = False
    for header in headers:
        if type(header) is not dict or header.get("schema") != HANDOFF_SCHEMA:
            raise ValueError("inbox header")
        created = header.get("created_at_ms")
        expires = header.get("expires_at_ms")
        if (
            type(header.get("to")) is not str or not header["to"]
            or type(header.get("id")) is not str or not header["id"]
            or "expires_at_ms" not in header
            or not _nonnegative(created) or created > at_ms
            or (expires is not None and (not _nonnegative(expires) or expires < created))
        ):
            raise ValueError("inbox header binding")
        pending |= expires is None or expires > at_ms
    return pending


def wake_outstanding(record, wake_id, thread):
    """Check whether a supplied wake record is still pending for this thread."""
    if (not isinstance(record, dict) or record.get("id") != wake_id
            or type(record.get("schema_version")) is not int
            or record["schema_version"] not in (1, 6, 7)
            or record.get("status") not in (
                "pending", "firing", "submitted", "failed", "cancelled", "expired", "archived"
            )):
        raise ValueError("record_unknown")
    target = record.get("target")
    if not isinstance(target, dict):
        raise ValueError("target_unknown")
    transport = target.get("transport")
    if (transport not in ("tmux", "native", "app-server", "openclaw_gateway", "runtime")
            or (record["schema_version"] == 6 and transport != "native")
            or (record["schema_version"] == 7 and transport != "runtime")):
        raise ValueError("target_unknown")
    target_thread = target.get("thread_id")
    if target_thread is not None and (
        not isinstance(target_thread, str) or not THREAD.fullmatch(target_thread)
    ):
        raise ValueError("target_unknown")
    if transport in ("native", "app-server") and target_thread is None:
        raise ValueError("target_unknown")
    return record["status"] in ("pending", "firing") and target_thread == thread


def helper_busy(rows):
    """Return True for active, None for uncertain or reserved, False for empty."""
    if type(rows) is not list:
        raise ValueError("helper inventory")
    states = set()
    for row in rows:
        state = row.get("state") if type(row) is dict else None
        if type(state) is not str or state not in {"active", "reserved", "uncertain"}:
            raise ValueError("helper state")
        states.add(state)
    if "active" in states:
        return True
    return None if states else False
