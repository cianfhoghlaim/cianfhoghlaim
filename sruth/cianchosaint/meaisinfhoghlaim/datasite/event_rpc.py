# CIANCHOSAINT — Asynchronous File-Based Event RPC (`syft-event` / `FastSyftBox` rewrite).
#
# Processes E2EE canonical-CBOR envelopes from `/inbox/requests/*.cbor` and writes
# signed, encrypted responses to `/outbox/responses/*.cbor`.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Asynchronous E2EE inbox/outbox RPC router for sovereign Datasite nodes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .crypto_channel import (
    DatasitePublicKeyBundle,
    EncryptedDatasiteEnvelope,
    open_datasite_envelope,
    seal_datasite_envelope,
)
from .node import SovereignDatasiteNode

RPCHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


class DatasiteEventRouter:
    """`FastSyftBox` / `syft-event` style RPC dispatcher layered over E2EE Datasite stores."""

    def __init__(self, node: SovereignDatasiteNode) -> None:
        self.node = node
        self._handlers: dict[str, RPCHandler] = {}
        self._nonce_counter: int = 0

    def on_request(self, endpoint: str) -> Callable[[RPCHandler], RPCHandler]:
        clean = endpoint.strip()

        def _register(fn: RPCHandler) -> RPCHandler:
            self._handlers[clean] = fn
            return fn

        return _register

    def register_handler(self, endpoint: str, handler: RPCHandler) -> None:
        self._handlers[endpoint.strip()] = handler

    def dispatch_envelope(
        self,
        *,
        envelope: EncryptedDatasiteEnvelope,
        sender_bundle: DatasitePublicKeyBundle,
        now_ts: int | None = None,
    ) -> EncryptedDatasiteEnvelope:
        """ACL-check, decrypt, route to handler, and seal encrypted response in `/outbox/responses/`."""
        self.node.policy.check_access(
            peer_org=envelope.sender_org,
            action="rpc",
            path=f"/inbox/requests/{envelope.endpoint}.cbor",
            payload_bytes=len(envelope.to_cbor_bytes()),
        )
        request_payload = open_datasite_envelope(
            envelope,
            recipient=self.node.keypair,
            sender_bundle=sender_bundle,
            replay_guard=self.node.replay_guard,
            now_ts=now_ts,
        )
        handler = self._handlers.get(envelope.endpoint)
        if handler is None:
            raise KeyError(
                f"No RPC handler registered for endpoint={envelope.endpoint!r} on {self.node.org_id!r}"
            )
        response_payload = handler(envelope.sender_org, request_payload)
        self._nonce_counter += 1
        response_envelope = seal_datasite_envelope(
            sender=self.node.keypair,
            recipient_bundle=sender_bundle,
            endpoint=f"{envelope.endpoint}.response",
            payload=response_payload,
            nonce=self._nonce_counter,
            now_ts=now_ts,
        )
        self.node.write_bytes(
            actor_org=self.node.org_id,
            path=f"/outbox/responses/{envelope.sender_org}_{envelope.nonce}.cbor",
            content=response_envelope.to_cbor_bytes(),
        )
        return response_envelope
