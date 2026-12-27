# CIANCHOSAINT — Sovereign Cryptographic Custody & Cross-Border Sharing Primitives.
#
# Translates defensive cryptographic data-integrity patterns (RFC 8949 canonical
# CBOR, algorithm-agile typed attestations with replay protection, auto-versioned
# append-only dossier chains, sorted-leaf Merkle proofs, and context-scoped
# HMAC-SHA256 pseudonymous commitments) into pure-Python, zero-external-chain
# modules for British Isles public-sector OSINT custody.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Sovereign cryptographic custody primitives for `sruth/cianchosaint`."""

from .canonical_cbor import (
    MAX_BATCH_SIZE,
    MAX_CBOR_BYTES,
    MAX_CBOR_DEPTH,
    build_merkle_batch_root,
    build_merkle_proof,
    compute_custody_sha256,
    decode_bounded_cbor,
    encode_canonical_cbor,
    verify_merkle_inclusion,
)
from .structured_attestation import (
    ALLOWED_ALGORITHMS,
    DEFAULT_EXPIRY_SECONDS,
    MAX_EXPIRY_SECONDS,
    MAX_VERSIONS_PER_RECORD,
    RESERVED_PQC_ALGORITHMS,
    AttestationError,
    CustodyAttestation,
    CustodyLedger,
    CustodyRecordVersion,
    derive_context_commitment,
    sign_attestation_ed25519,
    sign_attestation_p256,
    verify_attestation,
)

__all__ = [
    "ALLOWED_ALGORITHMS",
    "AttestationError",
    "CustodyAttestation",
    "CustodyLedger",
    "CustodyRecordVersion",
    "DEFAULT_EXPIRY_SECONDS",
    "MAX_BATCH_SIZE",
    "MAX_CBOR_BYTES",
    "MAX_CBOR_DEPTH",
    "MAX_EXPIRY_SECONDS",
    "MAX_VERSIONS_PER_RECORD",
    "RESERVED_PQC_ALGORITHMS",
    "build_merkle_batch_root",
    "build_merkle_proof",
    "compute_custody_sha256",
    "decode_bounded_cbor",
    "derive_context_commitment",
    "encode_canonical_cbor",
    "sign_attestation_ed25519",
    "sign_attestation_p256",
    "verify_attestation",
    "verify_merkle_inclusion",
]
