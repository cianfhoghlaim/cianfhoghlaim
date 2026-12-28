# CIANCHOSAINT — End-to-End Encrypted Datasite Channel (`syft-crypto` X3DH rewrite).
#
# Provides agency identity + ephemeral forward-secret envelope encryption using
# `X25519` ECDH + `Ed25519` identity signatures + `HKDF-SHA256` + `AES-256-GCM`
# over RFC 8949 Core Deterministic CBOR with replay protection (monotonic nonce
# + bounded TTL + seen-digest registry). Zero external daemon or package deps.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""E2EE X25519 + Ed25519 + AES-256-GCM envelopes for sovereign agency Datasites."""

from __future__ import annotations

import base64
import hashlib
import os
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from ..crypto_custody.canonical_cbor import decode_bounded_cbor, encode_canonical_cbor

X3DH_DOMAIN_INFO: bytes = b"cianchosaint-datasite-x3dh-v1"
ENVELOPE_SIGNING_DOMAIN: bytes = b"cianchosaint-datasite-envelope-v1\x00"
DEFAULT_TTL_SECONDS: int = 900  # 15 min
MAX_TTL_SECONDS: int = 3600  # 1 hour hard cap


class DatasiteCryptoError(ValueError):
    """Raised on envelope authentication, decryption, expiry, recipient, or replay failure."""


@dataclass(frozen=True)
class DatasitePublicKeyBundle:
    """Public identity + signed X25519 prekey bundle published for a sovereign Datasite."""

    org_id: str
    ed25519_public_b64: str
    x25519_prekey_b64: str
    prekey_signature_b64: str

    def verify_prekey_signature(self) -> None:
        """Verify that the X25519 static prekey was signed by the org's Ed25519 identity key."""
        try:
            ed_pub = ed25519.Ed25519PublicKey.from_public_bytes(base64.b64decode(self.ed25519_public_b64))
            x_pub = base64.b64decode(self.x25519_prekey_b64)
            sig = base64.b64decode(self.prekey_signature_b64)
            ed_pub.verify(sig, X3DH_DOMAIN_INFO + b"\x00" + self.org_id.encode("utf-8") + b"\x00" + x_pub)
        except (InvalidSignature, ValueError) as exc:
            raise DatasiteCryptoError(
                f"Invalid X25519 prekey signature for org_id={self.org_id!r}"
            ) from exc

    def x25519_public_key(self) -> x25519.X25519PublicKey:
        self.verify_prekey_signature()
        return x25519.X25519PublicKey.from_public_bytes(base64.b64decode(self.x25519_prekey_b64))

    def ed25519_public_key(self) -> ed25519.Ed25519PublicKey:
        return ed25519.Ed25519PublicKey.from_public_bytes(base64.b64decode(self.ed25519_public_b64))


class DatasiteKeyPair:
    """Agency sovereign identity (`Ed25519`) and static key-agreement (`X25519`) pair."""

    def __init__(self, org_id: str) -> None:
        clean = org_id.strip().lower()
        if not clean:
            raise DatasiteCryptoError("org_id must not be empty")
        self.org_id = clean
        self._ed_priv = ed25519.Ed25519PrivateKey.generate()
        self._x_priv = x25519.X25519PrivateKey.generate()
        x_pub_raw = self._x_priv.public_key().public_bytes_raw()
        self._prekey_sig = self._ed_priv.sign(
            X3DH_DOMAIN_INFO + b"\x00" + self.org_id.encode("utf-8") + b"\x00" + x_pub_raw
        )

    def public_bundle(self) -> DatasitePublicKeyBundle:
        return DatasitePublicKeyBundle(
            org_id=self.org_id,
            ed25519_public_b64=base64.b64encode(
                self._ed_priv.public_key().public_bytes_raw()
            ).decode("ascii"),
            x25519_prekey_b64=base64.b64encode(
                self._x_priv.public_key().public_bytes_raw()
            ).decode("ascii"),
            prekey_signature_b64=base64.b64encode(self._prekey_sig).decode("ascii"),
        )


@dataclass(frozen=True)
class EncryptedDatasiteEnvelope:
    """Signed, forward-secret E2EE envelope safe to traverse untrusted sync relays."""

    sender_org: str
    recipient_org: str
    endpoint: str
    nonce: int
    issued_at: int
    expires_at: int
    ephemeral_x25519_b64: str
    aes_nonce_b64: str
    ciphertext_b64: str
    signature_b64: str

    def header_map(self) -> dict[str, Any]:
        return {
            "aes_nonce_b64": self.aes_nonce_b64,
            "ciphertext_b64": self.ciphertext_b64,
            "endpoint": self.endpoint,
            "ephemeral_x25519_b64": self.ephemeral_x25519_b64,
            "expires_at": int(self.expires_at),
            "issued_at": int(self.issued_at),
            "nonce": int(self.nonce),
            "recipient_org": self.recipient_org,
            "sender_org": self.sender_org,
        }

    def signing_bytes(self) -> bytes:
        return ENVELOPE_SIGNING_DOMAIN + encode_canonical_cbor(self.header_map())

    def to_cbor_bytes(self) -> bytes:
        payload = self.header_map()
        payload["signature_b64"] = self.signature_b64
        return encode_canonical_cbor(payload)

    @classmethod
    def from_cbor_bytes(cls, data: bytes) -> EncryptedDatasiteEnvelope:
        obj = decode_bounded_cbor(data)
        if not isinstance(obj, dict):
            raise DatasiteCryptoError("Envelope CBOR root must be a map")
        return cls(
            sender_org=str(obj["sender_org"]),
            recipient_org=str(obj["recipient_org"]),
            endpoint=str(obj["endpoint"]),
            nonce=int(obj["nonce"]),
            issued_at=int(obj["issued_at"]),
            expires_at=int(obj["expires_at"]),
            ephemeral_x25519_b64=str(obj["ephemeral_x25519_b64"]),
            aes_nonce_b64=str(obj["aes_nonce_b64"]),
            ciphertext_b64=str(obj["ciphertext_b64"]),
            signature_b64=str(obj["signature_b64"]),
        )

    def digest_sha256(self) -> str:
        return hashlib.sha256(self.to_cbor_bytes()).hexdigest()


def _derive_session_key(
    *,
    dh_ephemeral: bytes,
    dh_static: bytes,
    sender_org: str,
    recipient_org: str,
    endpoint: str,
) -> bytes:
    salt = hashlib.sha256(
        f"{sender_org}->{recipient_org}:{endpoint}".encode("utf-8")
    ).digest()
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=X3DH_DOMAIN_INFO,
    ).derive(dh_ephemeral + dh_static)


def seal_datasite_envelope(
    *,
    sender: DatasiteKeyPair,
    recipient_bundle: DatasitePublicKeyBundle,
    endpoint: str,
    payload: dict[str, Any],
    nonce: int,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    now_ts: int | None = None,
) -> EncryptedDatasiteEnvelope:
    """Encrypt and sign `payload` using ephemeral X25519 + static X25519 + AES-256-GCM."""
    if ttl_seconds < 1 or ttl_seconds > MAX_TTL_SECONDS:
        raise DatasiteCryptoError(f"ttl_seconds={ttl_seconds} must be in 1..{MAX_TTL_SECONDS}")
    if nonce < 0:
        raise DatasiteCryptoError("nonce must be >= 0")

    recipient_x_pub = recipient_bundle.x25519_public_key()
    issued = int(datetime.now(UTC).timestamp()) if now_ts is None else int(now_ts)
    expires = issued + int(ttl_seconds)

    ephemeral_priv = x25519.X25519PrivateKey.generate()
    ephemeral_pub_raw = ephemeral_priv.public_key().public_bytes_raw()
    dh_ephemeral = ephemeral_priv.exchange(recipient_x_pub)
    dh_static = sender._x_priv.exchange(recipient_x_pub)
    key = _derive_session_key(
        dh_ephemeral=dh_ephemeral,
        dh_static=dh_static,
        sender_org=sender.org_id,
        recipient_org=recipient_bundle.org_id,
        endpoint=endpoint,
    )

    aes_nonce = os.urandom(12)
    aad = encode_canonical_cbor(
        {
            "endpoint": endpoint,
            "expires_at": expires,
            "issued_at": issued,
            "nonce": int(nonce),
            "recipient_org": recipient_bundle.org_id,
            "sender_org": sender.org_id,
        }
    )
    plaintext = encode_canonical_cbor(payload)
    ciphertext = AESGCM(key).encrypt(aes_nonce, plaintext, aad)

    unsigned = EncryptedDatasiteEnvelope(
        sender_org=sender.org_id,
        recipient_org=recipient_bundle.org_id,
        endpoint=endpoint,
        nonce=int(nonce),
        issued_at=issued,
        expires_at=expires,
        ephemeral_x25519_b64=base64.b64encode(ephemeral_pub_raw).decode("ascii"),
        aes_nonce_b64=base64.b64encode(aes_nonce).decode("ascii"),
        ciphertext_b64=base64.b64encode(ciphertext).decode("ascii"),
        signature_b64="",
    )
    sig = sender._ed_priv.sign(unsigned.signing_bytes())
    return EncryptedDatasiteEnvelope(
        **{
            **unsigned.__dict__,
            "signature_b64": base64.b64encode(sig).decode("ascii"),
        }
    )


class ReplayGuard:
    """Thread-safe per-sender nonce and digest replay detector."""

    def __init__(self) -> None:
        self._seen_digests: set[str] = set()
        self._seen_nonces: dict[str, set[int]] = {}
        self._lock = threading.Lock()

    def check_and_record(self, sender_org: str, nonce: int, digest: str) -> None:
        with self._lock:
            if digest in self._seen_digests:
                raise DatasiteCryptoError("Envelope digest replay detected")
            nonces = self._seen_nonces.setdefault(sender_org, set())
            if nonce in nonces:
                raise DatasiteCryptoError(
                    f"Envelope nonce replay detected for sender={sender_org!r}, nonce={nonce}"
                )
            self._seen_digests.add(digest)
            nonces.add(nonce)


def open_datasite_envelope(
    envelope: EncryptedDatasiteEnvelope,
    *,
    recipient: DatasiteKeyPair,
    sender_bundle: DatasitePublicKeyBundle,
    replay_guard: ReplayGuard | None = None,
    now_ts: int | None = None,
) -> dict[str, Any]:
    """Verify sender signature, expiry, recipient identity, replay guard, and decrypt."""
    if envelope.recipient_org != recipient.org_id:
        raise DatasiteCryptoError(
            f"Envelope recipient {envelope.recipient_org!r} != local org {recipient.org_id!r}"
        )
    if envelope.sender_org != sender_bundle.org_id:
        raise DatasiteCryptoError(
            f"Envelope sender {envelope.sender_org!r} != expected bundle org {sender_bundle.org_id!r}"
        )

    current = int(datetime.now(UTC).timestamp()) if now_ts is None else int(now_ts)
    if current > envelope.expires_at:
        raise DatasiteCryptoError("Datasite envelope expired")
    if envelope.expires_at < envelope.issued_at or (envelope.expires_at - envelope.issued_at) > MAX_TTL_SECONDS:
        raise DatasiteCryptoError("Invalid Datasite envelope validity window")

    try:
        sender_bundle.ed25519_public_key().verify(
            base64.b64decode(envelope.signature_b64),
            envelope.signing_bytes(),
        )
    except (InvalidSignature, ValueError) as exc:
        raise DatasiteCryptoError("Envelope Ed25519 sender signature failed") from exc

    sender_x_pub = sender_bundle.x25519_public_key()
    try:
        ephemeral_pub = x25519.X25519PublicKey.from_public_bytes(
            base64.b64decode(envelope.ephemeral_x25519_b64)
        )
        dh_ephemeral = recipient._x_priv.exchange(ephemeral_pub)
        dh_static = recipient._x_priv.exchange(sender_x_pub)
        key = _derive_session_key(
            dh_ephemeral=dh_ephemeral,
            dh_static=dh_static,
            sender_org=envelope.sender_org,
            recipient_org=envelope.recipient_org,
            endpoint=envelope.endpoint,
        )
        aad = encode_canonical_cbor(
            {
                "endpoint": envelope.endpoint,
                "expires_at": int(envelope.expires_at),
                "issued_at": int(envelope.issued_at),
                "nonce": int(envelope.nonce),
                "recipient_org": envelope.recipient_org,
                "sender_org": envelope.sender_org,
            }
        )
        plaintext = AESGCM(key).decrypt(
            base64.b64decode(envelope.aes_nonce_b64),
            base64.b64decode(envelope.ciphertext_b64),
            aad,
        )
    except (InvalidTag, ValueError) as exc:
        raise DatasiteCryptoError("AES-256-GCM envelope decryption/integrity failed") from exc

    if replay_guard is not None:
        replay_guard.check_and_record(
            envelope.sender_org, envelope.nonce, envelope.digest_sha256()
        )

    decoded = decode_bounded_cbor(plaintext)
    if not isinstance(decoded, dict):
        raise DatasiteCryptoError("Decrypted envelope payload must be a CBOR map")
    return decoded
