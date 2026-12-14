"""Deterministic evidence hashing, Soulbound ERC-20 ABI constants, and off-chain verification.

Matches the on-chain contracts:
- ``AchievementToken.sol`` (non-transferable ERC-20 achievement ledger)
- ``CredAnchor.sol`` (daily Merkle root anchor)
- ``RevocationList.sol`` (append-only on-chain revocation registry)
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, Field

HashAlgorithm = Literal["keccak256", "sha256"]

SOULBOUND_REVERT_REASON = (
    "AchievementToken: non-transferable - this is an educational achievement record, "
    "not a tradeable asset"
)

# ---------------------------------------------------------------------------
# Pure-Python Ethereum Keccak-256 (original Keccak padding 0x01, NOT NIST SHA3)
# ---------------------------------------------------------------------------

_KECCAK_RC: tuple[int, ...] = (
    0x0000000000000001,
    0x0000000000008082,
    0x800000000000808A,
    0x8000000080008000,
    0x000000000000808B,
    0x0000000080000001,
    0x8000000080008081,
    0x8000000000008009,
    0x000000000000008A,
    0x0000000000000088,
    0x0000000080008009,
    0x000000008000000A,
    0x000000008000808B,
    0x800000000000008B,
    0x8000000000008089,
    0x8000000000008003,
    0x8000000000008002,
    0x8000000000000080,
    0x000000000000800A,
    0x800000008000000A,
    0x8000000080008081,
    0x8000000000008080,
    0x0000000080000001,
    0x8000000080008008,
)

_KECCAK_ROT: tuple[tuple[int, ...], ...] = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)

_MASK64 = (1 << 64) - 1


def _rotl64(val: int, shift: int) -> int:
    return ((val << shift) | (val >> (64 - shift))) & _MASK64


def _keccak_f1600(state: list[int]) -> None:
    for rc in _KECCAK_RC:
        c = [state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rotl64(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]

        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rotl64(state[x + 5 * y], _KECCAK_ROT[x][y])

        for x in range(5):
            for y in range(5):
                idx = x + 5 * y
                state[idx] = b[idx] ^ ((~b[((x + 1) % 5) + 5 * y] & _MASK64) & b[((x + 2) % 5) + 5 * y])

        state[0] ^= rc


def keccak256_bytes(data: bytes) -> bytes:
    """Compute Ethereum Keccak-256 (32 bytes) with zero external C dependencies."""
    rate_bytes = 136  # 1088 bits for Keccak-256
    state = [0] * 25

    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate_bytes != 0:
        padded.append(0x00)
    padded[-1] |= 0x80

    for offset in range(0, len(padded), rate_bytes):
        block = padded[offset : offset + rate_bytes]
        for i in range(rate_bytes // 8):
            lane = int.from_bytes(block[8 * i : 8 * (i + 1)], "little")
            state[i] ^= lane
        _keccak_f1600(state)

    out = bytearray()
    for i in range(4):
        out.extend(state[i].to_bytes(8, "little"))
    return bytes(out)


def keccak256_hex(data: bytes | str) -> str:
    """Return ``0x``-prefixed 32-byte Ethereum Keccak-256 digest."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return "0x" + keccak256_bytes(raw).hex()


def _hash_bytes(data: bytes, algorithm: HashAlgorithm = "keccak256") -> bytes:
    if algorithm == "keccak256":
        return keccak256_bytes(data)
    if algorithm == "sha256":
        return hashlib.sha256(data).digest()
    raise ValueError(f"Unsupported hash algorithm: {algorithm!r}")


def _normalize_bytes32(hex_value: str) -> bytes:
    cleaned = hex_value[2:] if hex_value.startswith(("0x", "0X")) else hex_value
    if len(cleaned) != 64:
        raise ValueError(f"Expected 32-byte hex string (64 hex chars), got length {len(cleaned)}")
    return bytes.fromhex(cleaned)


def compute_evidence_hash(
    payload: Mapping[str, Any] | bytes | str,
    *,
    algorithm: HashAlgorithm = "keccak256",
) -> str:
    """Compute a deterministic 32-byte ``evidence_hash`` (``0x``-prefixed hex).

    Mappings are canonicalized with sorted keys, compact separators, and UTF-8
    encoding so identical evidence objects hash identically across Python and TS.
    """
    if isinstance(payload, Mapping):
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    elif isinstance(payload, str):
        canonical = payload.encode("utf-8")
    elif isinstance(payload, (bytes, bytearray)):
        canonical = bytes(payload)
    else:
        raise TypeError(f"Unsupported evidence payload type: {type(payload).__name__}")

    return "0x" + _hash_bytes(canonical, algorithm=algorithm).hex()


def _hash_sorted_pair(a: bytes, b: bytes, algorithm: HashAlgorithm) -> bytes:
    left, right = (a, b) if a <= b else (b, a)
    return _hash_bytes(left + right, algorithm=algorithm)


def compute_merkle_root(
    leaves: Sequence[str],
    *,
    algorithm: HashAlgorithm = "keccak256",
) -> str:
    """Compute OpenZeppelin-compatible sorted-leaf / sorted-pair Merkle root.

    Matches ``RevocationList.computeRootFromSortedLeaves`` on-chain.
    """
    if not leaves:
        return "0x" + ("00" * 32)

    level = sorted(_normalize_bytes32(leaf) for leaf in leaves)
    while len(level) > 1:
        next_level: list[bytes] = []
        for idx in range(0, len(level), 2):
            if idx + 1 < len(level):
                next_level.append(_hash_sorted_pair(level[idx], level[idx + 1], algorithm))
            else:
                next_level.append(level[idx])
        level = next_level
    return "0x" + level[0].hex()


def build_merkle_proof(
    leaves: Sequence[str],
    target_leaf: str,
    *,
    algorithm: HashAlgorithm = "keccak256",
) -> list[str]:
    """Build a sorted-pair Merkle inclusion proof for ``target_leaf``."""
    target = _normalize_bytes32(target_leaf)
    level = sorted(_normalize_bytes32(leaf) for leaf in leaves)
    if target not in level:
        raise ValueError("Target leaf is not present in the provided leaf set")

    proof: list[str] = []
    idx = level.index(target)
    while len(level) > 1:
        if idx % 2 == 0:
            if idx + 1 < len(level):
                proof.append("0x" + level[idx + 1].hex())
        else:
            proof.append("0x" + level[idx - 1].hex())

        next_level: list[bytes] = []
        for i in range(0, len(level), 2):
            if i + 1 < len(level):
                next_level.append(_hash_sorted_pair(level[i], level[i + 1], algorithm))
            else:
                next_level.append(level[i])
        level = next_level
        idx //= 2
    return proof


def verify_merkle_proof(
    leaf: str,
    proof: Sequence[str],
    merkle_root: str,
    *,
    algorithm: HashAlgorithm = "keccak256",
) -> bool:
    """Verify a sorted-pair Merkle inclusion proof against ``merkle_root``."""
    try:
        computed = _normalize_bytes32(leaf)
        expected = _normalize_bytes32(merkle_root)
        for sibling_hex in proof:
            sibling = _normalize_bytes32(sibling_hex)
            computed = _hash_sorted_pair(computed, sibling, algorithm)
        return computed == expected
    except ValueError:
        return False


class SoulboundCredential(BaseModel):
    """Off-chain representation of a soulbound educational achievement credential."""

    student_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    badge_id: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=1)
    evidence: dict[str, Any] = Field(default_factory=dict)
    evidence_hash: str = Field(..., pattern=r"^0x[a-fA-F0-9]{64}$")
    batch_id: str = Field(default="")
    merkle_root: str | None = Field(default=None, pattern=r"^0x[a-fA-F0-9]{64}$")
    merkle_proof: list[str] = Field(default_factory=list)
    amount: int = Field(default=10, ge=0)
    transferable: bool = Field(default=False)


class CredentialVerificationResult(BaseModel):
    """Structured outcome of off-chain soulbound credential verification."""

    valid: bool
    evidence_hash_matches: bool
    merkle_proof_valid: bool | None
    is_revoked: bool
    soulbound_enforced: bool
    computed_evidence_hash: str
    reasons: list[str] = Field(default_factory=list)


def verify_soulbound_credential(
    credential: SoulboundCredential,
    *,
    revoked_hashes: Iterable[str] = (),
    algorithm: HashAlgorithm = "keccak256",
) -> CredentialVerificationResult:
    """Verify a ``SoulboundCredential`` off-chain.

    Checks:
    1. Deterministic recomputation of ``evidence_hash`` from ``credential.evidence``
    2. Non-transferable soulbound invariant (``transferable is False``)
    3. Absence from ``revoked_hashes``
    4. Optional Merkle inclusion proof against ``credential.merkle_root``
    """
    reasons: list[str] = []
    computed = compute_evidence_hash(credential.evidence, algorithm=algorithm)
    hash_ok = computed.lower() == credential.evidence_hash.lower()
    if not hash_ok:
        reasons.append(
            f"evidence_hash mismatch: expected {credential.evidence_hash}, computed {computed}"
        )

    soulbound_ok = not credential.transferable
    if not soulbound_ok:
        reasons.append("credential violates soulbound non-transferability invariant")

    revoked_norm = {h.lower() for h in revoked_hashes}
    is_revoked = credential.evidence_hash.lower() in revoked_norm
    if is_revoked:
        reasons.append("credential evidence_hash is present on RevocationList")

    merkle_ok: bool | None = None
    if credential.merkle_root is not None:
        merkle_ok = verify_merkle_proof(
            credential.evidence_hash,
            credential.merkle_proof,
            credential.merkle_root,
            algorithm=algorithm,
        )
        if not merkle_ok:
            reasons.append("Merkle proof failed verification against CredAnchor merkle_root")

    valid = hash_ok and soulbound_ok and (not is_revoked) and (merkle_ok is not False)
    return CredentialVerificationResult(
        valid=valid,
        evidence_hash_matches=hash_ok,
        merkle_proof_valid=merkle_ok,
        is_revoked=is_revoked,
        soulbound_enforced=soulbound_ok,
        computed_evidence_hash=computed,
        reasons=reasons,
    )


# ---------------------------------------------------------------------------
# Canonical Solidity ABI Constants
# ---------------------------------------------------------------------------

ACHIEVEMENT_TOKEN_ABI: tuple[dict[str, Any], ...] = (
    {
        "type": "constructor",
        "inputs": [
            {"name": "initialMinter", "type": "address"},
            {"name": "initialRevocationList", "type": "address"},
        ],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "name",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "symbol",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "decimals",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "MAX_SUPPLY",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "MINT_AMOUNT_PER_BADGE",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "totalSupply",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "balanceOf",
        "inputs": [{"name": "student", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "balanceOfRaw",
        "inputs": [{"name": "student", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "effectiveBalanceOf",
        "inputs": [{"name": "student", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "owner",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "minter",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "revocationList",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "mintedForEvidence",
        "inputs": [{"name": "evidenceHash", "type": "bytes32"}],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "mintedAmountForEvidence",
        "inputs": [{"name": "evidenceHash", "type": "bytes32"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "mint",
        "inputs": [
            {"name": "student", "type": "address"},
            {"name": "evidenceHash", "type": "bytes32"},
        ],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "_isRevoked",
        "inputs": [{"name": "evidenceHash", "type": "bytes32"}],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "transfer",
        "inputs": [
            {"name": "to", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "transferFrom",
        "inputs": [
            {"name": "from", "type": "address"},
            {"name": "to", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "approve",
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "allowance",
        "inputs": [
            {"name": "owner", "type": "address"},
            {"name": "spender", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "rotateMinter",
        "inputs": [{"name": "newMinter", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "rotateOwner",
        "inputs": [{"name": "newOwner", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "setRevocationList",
        "inputs": [{"name": "newRevocationList", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "event",
        "name": "AchievementMinted",
        "inputs": [
            {"name": "student", "type": "address", "indexed": True},
            {"name": "amount", "type": "uint256", "indexed": False},
            {"name": "evidenceHash", "type": "bytes32", "indexed": True},
        ],
    },
    {
        "type": "event",
        "name": "OwnerRotated",
        "inputs": [
            {"name": "previousOwner", "type": "address", "indexed": True},
            {"name": "newOwner", "type": "address", "indexed": True},
        ],
    },
    {
        "type": "event",
        "name": "MinterRotated",
        "inputs": [
            {"name": "previousMinter", "type": "address", "indexed": True},
            {"name": "newMinter", "type": "address", "indexed": True},
        ],
    },
    {
        "type": "event",
        "name": "RevocationListSet",
        "inputs": [
            {"name": "previousList", "type": "address", "indexed": True},
            {"name": "newList", "type": "address", "indexed": True},
        ],
    },
)

CRED_ANCHOR_ABI: tuple[dict[str, Any], ...] = (
    {
        "type": "constructor",
        "inputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "owner",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "publish",
        "inputs": [
            {"name": "batchId", "type": "string"},
            {"name": "merkleRoot", "type": "bytes32"},
            {"name": "leafCount", "type": "uint256"},
        ],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "getAnchor",
        "inputs": [{"name": "batchId", "type": "string"}],
        "outputs": [
            {"name": "merkleRoot", "type": "bytes32"},
            {"name": "timestamp", "type": "uint256"},
            {"name": "leafCount", "type": "uint256"},
        ],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "rotateOwner",
        "inputs": [{"name": "newOwner", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "transferOwnership",
        "inputs": [{"name": "newOwner", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "event",
        "name": "AnchorPublished",
        "inputs": [
            {"name": "batchId", "type": "string", "indexed": True},
            {"name": "merkleRoot", "type": "bytes32", "indexed": False},
            {"name": "leafCount", "type": "uint256", "indexed": False},
            {"name": "timestamp", "type": "uint256", "indexed": False},
        ],
    },
    {
        "type": "event",
        "name": "OwnerRotated",
        "inputs": [
            {"name": "previousOwner", "type": "address", "indexed": True},
            {"name": "newOwner", "type": "address", "indexed": True},
        ],
    },
)

REVOCATION_LIST_ABI: tuple[dict[str, Any], ...] = (
    {
        "type": "constructor",
        "inputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "owner",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "revoke",
        "inputs": [
            {"name": "evidenceHash", "type": "bytes32"},
            {"name": "reason", "type": "string"},
        ],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "isRevoked",
        "inputs": [{"name": "evidenceHash", "type": "bytes32"}],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "totalRevocations",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "revokedAtIndex",
        "inputs": [{"name": "index", "type": "uint256"}],
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "computeRootFromSortedLeaves",
        "inputs": [{"name": "sortedLeaves", "type": "bytes32[]"}],
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "pure",
    },
    {
        "type": "function",
        "name": "rotateOwner",
        "inputs": [{"name": "newOwner", "type": "address"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "event",
        "name": "Revoked",
        "inputs": [
            {"name": "evidenceHash", "type": "bytes32", "indexed": True},
            {"name": "reason", "type": "string", "indexed": False},
            {"name": "revokedBy", "type": "address", "indexed": True},
            {"name": "timestamp", "type": "uint256", "indexed": False},
        ],
    },
    {
        "type": "event",
        "name": "RevocationReplayed",
        "inputs": [
            {"name": "evidenceHash", "type": "bytes32", "indexed": True},
            {"name": "replayedBy", "type": "address", "indexed": True},
            {"name": "timestamp", "type": "uint256", "indexed": False},
        ],
    },
    {
        "type": "event",
        "name": "OwnerRotated",
        "inputs": [
            {"name": "previousOwner", "type": "address", "indexed": True},
            {"name": "newOwner", "type": "address", "indexed": True},
        ],
    },
)
