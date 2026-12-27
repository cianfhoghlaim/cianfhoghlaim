# CIANCHOSAINT — Zero-dependency RFC 8949 Core Deterministic CBOR & Merkle Proofs.
#
# Remediates Havona SECURITY_ANALYSIS.md §4.1 (unvalidated CBOR decode) and
# §3.1 (unbounded batch loops) by enforcing strict size, depth, canonical-key,
# and batch-count limits fail-closed before materializing decoded objects.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Deterministic RFC 8949 CBOR codec, bounded validator, and sorted-leaf Merkle proofs."""

from __future__ import annotations

import hashlib
import math
import struct
from collections.abc import Mapping, Sequence
from typing import Any

MAX_CBOR_BYTES: int = 1_048_576  # 1 MiB hard cap per custody envelope
MAX_CBOR_DEPTH: int = 16
MAX_BATCH_SIZE: int = 50


def _encode_head(major: int, value: int) -> bytes:
    """Encode an RFC 8949 major type + minimal-length unsigned integer."""
    if value < 0:
        raise ValueError(f"CBOR head value must be non-negative, got {value}")
    prefix = major << 5
    if value < 24:
        return bytes([prefix | value])
    if value <= 0xFF:
        return struct.pack(">BB", prefix | 24, value)
    if value <= 0xFFFF:
        return struct.pack(">BH", prefix | 25, value)
    if value <= 0xFFFFFFFF:
        return struct.pack(">BI", prefix | 26, value)
    if value <= 0xFFFFFFFFFFFFFFFF:
        return struct.pack(">BQ", prefix | 27, value)
    raise ValueError(f"CBOR integer exceeds uint64 range: {value}")


def encode_canonical_cbor(value: Any, *, _depth: int = 0) -> bytes:
    """Encode a Python value using RFC 8949 Section 4.2 Core Deterministic CBOR.

    Map keys are encoded deterministically and sorted by their encoded byte
    sequence in bytewise lexicographic order (RFC 8949 §4.2.1).
    """
    if _depth > MAX_CBOR_DEPTH:
        raise ValueError(f"CBOR nesting depth exceeds MAX_CBOR_DEPTH={MAX_CBOR_DEPTH}")

    if value is None:
        return b"\xf6"
    if isinstance(value, bool):
        return b"\xf5" if value else b"\xf4"
    if isinstance(value, int):
        if value >= 0:
            return _encode_head(0, value)
        return _encode_head(1, -1 - value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float not permitted in canonical CBOR: {value!r}")
        return struct.pack(">Bd", 0xFB, value)
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        return _encode_head(2, len(raw)) + raw
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return _encode_head(3, len(raw)) + raw
    if isinstance(value, Mapping):
        encoded_pairs: list[tuple[bytes, bytes]] = []
        for k, v in value.items():
            ek = encode_canonical_cbor(k, _depth=_depth + 1)
            ev = encode_canonical_cbor(v, _depth=_depth + 1)
            encoded_pairs.append((ek, ev))
        # RFC 8949 §4.2.1 deterministic map key sorting: bytewise lexicographic
        # (Wait: RFC 8949 §4.2.1 uses bytewise lexicographic order of encoded keys.)
        encoded_pairs.sort(key=lambda pair: pair[0])
        # Reject duplicate encoded keys
        for idx in range(1, len(encoded_pairs)):
            if encoded_pairs[idx][0] == encoded_pairs[idx - 1][0]:
                raise ValueError("Duplicate canonical CBOR map key detected")
        out = bytearray(_encode_head(5, len(encoded_pairs)))
        for ek, ev in encoded_pairs:
            out.extend(ek)
            out.extend(ev)
        result = bytes(out)
        if len(result) > MAX_CBOR_BYTES:
            raise ValueError(f"Encoded CBOR exceeds MAX_CBOR_BYTES={MAX_CBOR_BYTES}")
        return result
    if isinstance(value, Sequence):
        out = bytearray(_encode_head(4, len(value)))
        for item in value:
            out.extend(encode_canonical_cbor(item, _depth=_depth + 1))
        result = bytes(out)
        if len(result) > MAX_CBOR_BYTES:
            raise ValueError(f"Encoded CBOR exceeds MAX_CBOR_BYTES={MAX_CBOR_BYTES}")
        return result

    raise TypeError(f"Unsupported type for canonical CBOR encoding: {type(value).__name__}")


def _read_uint(data: memoryview, pos: int, ai: int) -> tuple[int, int]:
    """Read an RFC 8949 additional-info argument enforcing minimal encoding."""
    if ai < 24:
        return ai, pos
    if ai == 24:
        if pos + 1 > len(data):
            raise ValueError("Truncated CBOR uint8")
        val = data[pos]
        if val < 24:
            raise ValueError(f"Non-canonical CBOR uint8 encoding: {val}")
        return val, pos + 1
    if ai == 25:
        if pos + 2 > len(data):
            raise ValueError("Truncated CBOR uint16")
        (val,) = struct.unpack_from(">H", data, pos)
        if val <= 0xFF:
            raise ValueError(f"Non-canonical CBOR uint16 encoding: {val}")
        return val, pos + 2
    if ai == 26:
        if pos + 4 > len(data):
            raise ValueError("Truncated CBOR uint32")
        (val,) = struct.unpack_from(">I", data, pos)
        if val <= 0xFFFF:
            raise ValueError(f"Non-canonical CBOR uint32 encoding: {val}")
        return val, pos + 4
    if ai == 27:
        if pos + 8 > len(data):
            raise ValueError("Truncated CBOR uint64")
        (val,) = struct.unpack_from(">Q", data, pos)
        if val <= 0xFFFFFFFF:
            raise ValueError(f"Non-canonical CBOR uint64 encoding: {val}")
        return val, pos + 8
    raise ValueError(f"Indefinite or invalid CBOR additional info: {ai}")


def _decode_item(
    data: memoryview,
    pos: int,
    *,
    depth: int,
    max_depth: int,
) -> tuple[Any, int]:
    if depth > max_depth:
        raise ValueError(f"CBOR nesting depth exceeds max_depth={max_depth}")
    if pos >= len(data):
        raise ValueError("Unexpected end of CBOR payload")

    initial = data[pos]
    major = initial >> 5
    ai = initial & 0x1F
    pos += 1

    if major == 0:
        return _read_uint(data, pos, ai)
    if major == 1:
        val, pos = _read_uint(data, pos, ai)
        return -1 - val, pos
    if major == 2:
        length, pos = _read_uint(data, pos, ai)
        if pos + length > len(data):
            raise ValueError("Truncated CBOR byte string")
        return bytes(data[pos : pos + length]), pos + length
    if major == 3:
        length, pos = _read_uint(data, pos, ai)
        if pos + length > len(data):
            raise ValueError("Truncated CBOR text string")
        try:
            text = bytes(data[pos : pos + length]).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Invalid UTF-8 in CBOR text string") from exc
        return text, pos + length
    if major == 4:
        length, pos = _read_uint(data, pos, ai)
        if length > MAX_CBOR_BYTES:
            raise ValueError("CBOR array length exceeds safety cap")
        items: list[Any] = []
        for _ in range(length):
            item, pos = _decode_item(data, pos, depth=depth + 1, max_depth=max_depth)
            items.append(item)
        return items, pos
    if major == 5:
        length, pos = _read_uint(data, pos, ai)
        if length > MAX_CBOR_BYTES:
            raise ValueError("CBOR map length exceeds safety cap")
        result: dict[Any, Any] = {}
        prev_key_bytes: bytes | None = None
        for _ in range(length):
            k_start = pos
            key, pos = _decode_item(data, pos, depth=depth + 1, max_depth=max_depth)
            k_bytes = bytes(data[k_start:pos])
            if prev_key_bytes is not None and k_bytes <= prev_key_bytes:
                raise ValueError("Non-canonical CBOR map key ordering or duplicate key")
            prev_key_bytes = k_bytes
            val, pos = _decode_item(data, pos, depth=depth + 1, max_depth=max_depth)
            result[key] = val
        return result, pos
    if major == 7:
        if ai == 20:
            return False, pos
        if ai == 21:
            return True, pos
        if ai == 22:
            return None, pos
        if ai == 27:
            if pos + 8 > len(data):
                raise ValueError("Truncated CBOR float64")
            (val,) = struct.unpack_from(">d", data, pos)
            if not math.isfinite(val):
                raise ValueError("Non-finite float64 rejected in canonical CBOR")
            return val, pos + 8
    raise ValueError(f"Unsupported CBOR major={major}, additional_info={ai}")


def decode_bounded_cbor(
    payload: bytes,
    *,
    max_bytes: int = MAX_CBOR_BYTES,
    max_depth: int = MAX_CBOR_DEPTH,
) -> Any:
    """Validate and decode a canonical RFC 8949 CBOR payload fail-closed."""
    if not isinstance(payload, (bytes, bytearray)):
        raise ValueError("CBOR payload must be bytes")
    if len(payload) == 0:
        raise ValueError("CBOR payload must not be empty")
    if len(payload) > max_bytes:
        raise ValueError(f"CBOR payload size {len(payload)} exceeds max_bytes={max_bytes}")

    view = memoryview(payload)
    decoded, end_pos = _decode_item(view, 0, depth=0, max_depth=max_depth)
    if end_pos != len(view):
        raise ValueError(f"Trailing bytes after CBOR item ({len(view) - end_pos} extra bytes)")
    return decoded


def compute_custody_sha256(payload: Any) -> str:
    """Return the deterministic 64-char lowercase SHA-256 hex digest of canonical CBOR."""
    encoded = encode_canonical_cbor(payload)
    return hashlib.sha256(encoded).hexdigest()


def _validate_sha256_hex(digest: str, *, label: str = "digest") -> str:
    norm = digest.strip().lower()
    if norm.startswith("0x"):
        norm = norm[2:]
    if len(norm) != 64:
        raise ValueError(f"{label} must be 64 hex chars, got length {len(norm)}")
    try:
        bytes.fromhex(norm)
    except ValueError as exc:
        raise ValueError(f"{label} contains non-hex characters") from exc
    return norm


def _hash_pair(left: str, right: str) -> str:
    """Canonical sorted-pair SHA-256 hashing matching OpenZeppelin convention."""
    lo, hi = (left, right) if left <= right else (right, left)
    return hashlib.sha256(bytes.fromhex(lo) + bytes.fromhex(hi)).hexdigest()


def build_merkle_batch_root(
    leaf_hashes: Sequence[str],
    *,
    max_batch_size: int = MAX_BATCH_SIZE,
) -> str:
    """Compute a deterministic sorted-leaf Merkle root for a custody batch."""
    if len(leaf_hashes) > max_batch_size:
        raise ValueError(f"Batch size {len(leaf_hashes)} exceeds max_batch_size={max_batch_size}")
    if not leaf_hashes:
        return hashlib.sha256(b"").hexdigest()
    level = sorted(_validate_sha256_hex(h, label="leaf_hash") for h in leaf_hashes)
    while len(level) > 1:
        next_level: list[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(_hash_pair(left, right))
        level = next_level
    return level[0]


def build_merkle_proof(
    target_leaf: str,
    leaf_hashes: Sequence[str],
    *,
    max_batch_size: int = MAX_BATCH_SIZE,
) -> list[str]:
    """Build a sibling-hash inclusion proof for `target_leaf` within sorted `leaf_hashes`."""
    if len(leaf_hashes) > max_batch_size:
        raise ValueError(f"Batch size {len(leaf_hashes)} exceeds max_batch_size={max_batch_size}")
    target = _validate_sha256_hex(target_leaf, label="target_leaf")
    level = sorted(_validate_sha256_hex(h, label="leaf_hash") for h in leaf_hashes)
    if target not in level:
        raise ValueError(f"target_leaf {target!r} is not present in leaf_hashes")

    idx = level.index(target)
    proof: list[str] = []
    while len(level) > 1:
        sibling_idx = idx ^ 1
        sibling = level[sibling_idx] if sibling_idx < len(level) else level[idx]
        proof.append(sibling)
        next_level: list[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(_hash_pair(left, right))
        level = next_level
        idx //= 2
    return proof


def verify_merkle_inclusion(
    target_leaf: str,
    merkle_root: str,
    proof: Sequence[str],
) -> bool:
    """Verify a sorted-pair Merkle inclusion proof against `merkle_root`."""
    current = _validate_sha256_hex(target_leaf, label="target_leaf")
    expected = _validate_sha256_hex(merkle_root, label="merkle_root")
    for sibling in proof:
        sib = _validate_sha256_hex(sibling, label="sibling")
        current = _hash_pair(current, sib)
    return current == expected
