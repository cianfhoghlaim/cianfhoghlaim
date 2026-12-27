"""tuatha.badges.anchor_merkle — MerkleAnchorService for sorted-leaf proofs.

Supports both `sha256` (default off-chain/anchor.py) and `keccak256`
(matching `RevocationList.sol::computeRootFromSortedLeaves` byte-for-byte
when available). Replaces the earlier `AnchorMerkleStub`.
"""
from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

HashMode = Literal["sha256", "keccak256"]


def _normalize_hex64(value: str, *, label: str = "hash") -> str:
    norm = value.strip().lower()
    if norm.startswith("0x"):
        norm = norm[2:]
    if len(norm) != 64:
        raise ValueError(f"{label} must be 64 hex chars, got {len(norm)}")
    bytes.fromhex(norm)
    return norm


def _hash_pair(left: str, right: str, mode: HashMode) -> str:
    lo, hi = (left, right) if left <= right else (right, left)
    combined = bytes.fromhex(lo) + bytes.fromhex(hi)
    if mode == "sha256":
        return hashlib.sha256(combined).hexdigest()
    # Optional keccak256 if eth_hash / pycryptodome is installed; otherwise fail explicitly.
    try:
        from Crypto.Hash import keccak  # type: ignore[import-untyped]

        k = keccak.new(digest_bits=256)
        k.update(combined)
        return k.hexdigest()
    except ImportError:
        try:
            from eth_hash.auto import keccak as eth_keccak  # type: ignore[import-untyped]

            return eth_keccak(combined).hex()
        except ImportError as exc:
            raise RuntimeError(
                "keccak256 mode requires pycryptodome or eth-hash; use mode='sha256'."
            ) from exc


@dataclass
class MerkleAnchorService:
    """Computes deterministic sorted-leaf Merkle roots and inclusion proofs."""

    mode: HashMode = "sha256"

    def compute_root(self, leaves: Sequence[str]) -> str:
        if not leaves:
            return hashlib.sha256(b"").hexdigest() if self.mode == "sha256" else "0" * 64
        level = sorted(_normalize_hex64(h, label="leaf") for h in leaves)
        while len(level) > 1:
            next_level: list[str] = []
            for i in range(0, len(level), 2):
                left = level[i]
                right = level[i + 1] if i + 1 < len(level) else left
                next_level.append(_hash_pair(left, right, self.mode))
            level = next_level
        return level[0]

    def build_proof(self, target_leaf: str, leaves: Sequence[str]) -> list[str]:
        target = _normalize_hex64(target_leaf, label="target_leaf")
        level = sorted(_normalize_hex64(h, label="leaf") for h in leaves)
        if target not in level:
            raise ValueError(f"target_leaf {target!r} not found in leaves")
        idx = level.index(target)
        proof: list[str] = []
        while len(level) > 1:
            sib_idx = idx ^ 1
            proof.append(level[sib_idx] if sib_idx < len(level) else level[idx])
            next_level: list[str] = []
            for i in range(0, len(level), 2):
                left = level[i]
                right = level[i + 1] if i + 1 < len(level) else left
                next_level.append(_hash_pair(left, right, self.mode))
            level = next_level
            idx //= 2
        return proof

    def verify_proof(
        self,
        target_leaf: str,
        merkle_root: str,
        proof: Sequence[str],
    ) -> bool:
        current = _normalize_hex64(target_leaf, label="target_leaf")
        expected = _normalize_hex64(merkle_root, label="merkle_root")
        for sibling in proof:
            current = _hash_pair(current, _normalize_hex64(sibling, label="sibling"), self.mode)
        return current == expected


# Backwards-compatible alias for any legacy callers referencing AnchorMerkleStub
AnchorMerkleStub = MerkleAnchorService

__all__ = ["AnchorMerkleStub", "HashMode", "MerkleAnchorService"]
