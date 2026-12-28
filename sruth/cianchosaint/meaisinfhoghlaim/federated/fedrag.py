# CIANCHOSAINT — Clearance-Locked Cross-Agency `FedRAG` (OpenMined `FedRAG` rewrite).
#
# Broadcasts a query to authorized agency Datasite peers (`ga`, `psni`, `met`,
# `mi5_palace_barracks`, `mod`, `idf`). Each peer executes local retrieval over
# its own corpus, redacts restricted markers, and returns bounded snippets with
# provenance digests. If ANY contributing peer is `INTERNAL` or `RESTRICTED`,
# synthesis clearance automatically elevates to local-only Tier-3 Unsloth Gemma 4
# (`allow_cloud_egress = False`).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Offline-capable, clearance-locked Cross-Agency Federated RAG coordinator."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    from ...agents.cianchosaint.security import (
        CLEARANCE_RANK,
        ClearanceScope,
        get_clearance_policy,
        normalize_clearance_scope,
    )
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from agents.cianchosaint.security import (
        CLEARANCE_RANK,
        ClearanceScope,
        get_clearance_policy,
        normalize_clearance_scope,
    )
from ..crypto_custody.canonical_cbor import build_merkle_batch_root, compute_custody_sha256

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_REDACT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\b(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?)\d{3,4}[\s-]?\d{3,4}\b"),
)


def deterministic_hash_embed(text: str, *, dim: int = 128) -> np.ndarray:
    """Offline deterministic token + bigram hashing embedder (zero external downloads).

    Production air-gapped deployments may inject a local `BAAI/bge-m3` / LanceDB
    embedder callback with identical signature.
    """
    vec = np.zeros(dim, dtype=np.float64)
    tokens = _TOKEN_RE.findall(str(text or "").lower())
    if not tokens:
        return vec
    features = list(tokens)
    features.extend(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))
    for feat in features:
        h = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm > 0.0 else vec


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def redact_sensitive_patterns(text: str) -> str:
    """Strip obvious personal contact identifiers before returning cross-agency snippets."""
    redacted = str(text)
    for pat in _REDACT_PATTERNS:
        redacted = pat.sub("[REDACTED]", redacted)
    return redacted


@dataclass(frozen=True)
class FedRAGDocument:
    """Local document entry owned inside one agency's Datasite index."""

    doc_id: str
    title: str
    text: str
    source_url: str = ""
    jurisdiction: str = "cross_border_cta"
    clearance_scope: str = "public"


@dataclass(frozen=True)
class FedRAGHit:
    """Sanitized retrieval snippet returned by one Datasite peer."""

    org_id: str
    jurisdiction: str
    doc_id: str
    title: str
    snippet: str
    score: float
    source_url: str
    clearance_scope: str
    custody_sha256: str


@dataclass
class DatasiteRAGPeer:
    """One sovereign Datasite's local vector index (never exposes raw corpus externally)."""

    org_id: str
    jurisdiction: str
    clearance_scope: str = "public"
    documents: list[FedRAGDocument] = field(default_factory=list)
    allowed_requesters: frozenset[str] = field(default_factory=frozenset)
    embed_fn: Callable[[str], np.ndarray] = deterministic_hash_embed
    _index: dict[str, np.ndarray] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self.org_id = self.org_id.strip().lower()
        self.jurisdiction = self.jurisdiction.strip().lower()
        self.clearance_scope = normalize_clearance_scope(self.clearance_scope).value
        self.rebuild_index()

    def rebuild_index(self) -> None:
        self._index = {
            doc.doc_id: self.embed_fn(f"{doc.title} {doc.text}") for doc in self.documents
        }

    def add_document(self, doc: FedRAGDocument) -> None:
        self.documents.append(doc)
        self._index[doc.doc_id] = self.embed_fn(f"{doc.title} {doc.text}")

    def retrieve_local(
        self,
        *,
        query: str,
        requester_org: str,
        top_k: int = 2,
    ) -> list[FedRAGHit]:
        """Run local similarity search and return redacted, custody-sealed top-k hits."""
        req = requester_org.strip().lower()
        if self.allowed_requesters and req not in self.allowed_requesters and req != self.org_id:
            return []
        q_vec = self.embed_fn(query)
        scored: list[tuple[float, FedRAGDocument]] = []
        for doc in self.documents:
            sim = _cosine_similarity(self._index[doc.doc_id], q_vec)
            scored.append((sim, doc))
        scored.sort(key=lambda item: item[0], reverse=True)

        hits: list[FedRAGHit] = []
        for sim, doc in scored[: max(1, top_k)]:
            if sim <= 0.0:
                continue
            snippet = redact_sensitive_patterns(doc.text[:360])
            hit_scope = normalize_clearance_scope(
                max(
                    (self.clearance_scope, doc.clearance_scope),
                    key=lambda s: CLEARANCE_RANK[normalize_clearance_scope(s)],
                )
            ).value
            digest = compute_custody_sha256(
                {
                    "doc_id": doc.doc_id,
                    "org_id": self.org_id,
                    "snippet": snippet,
                    "source_url": doc.source_url,
                }
            )
            hits.append(
                FedRAGHit(
                    org_id=self.org_id,
                    jurisdiction=self.jurisdiction,
                    doc_id=doc.doc_id,
                    title=doc.title,
                    snippet=snippet,
                    score=round(sim, 6),
                    source_url=doc.source_url,
                    clearance_scope=hit_scope,
                    custody_sha256=digest,
                )
            )
        return hits


class CrossAgencyFedRAGCoordinator:
    """Broadcasts federated RAG queries while locking synthesis clearance to the strictest peer."""

    def __init__(self, peers: Sequence[DatasiteRAGPeer] = ()) -> None:
        self._peers: dict[str, DatasiteRAGPeer] = {p.org_id: p for p in peers}

    def register_peer(self, peer: DatasiteRAGPeer) -> None:
        self._peers[peer.org_id] = peer

    def list_peers(self) -> list[str]:
        return sorted(self._peers.keys())

    def query(
        self,
        *,
        query: str,
        requester_org: str,
        target_orgs: Sequence[str] | None = None,
        per_peer_k: int = 2,
        final_k: int = 5,
    ) -> dict[str, Any]:
        """Query selected agency Datasites and compute clearance-locked synthesis routing."""
        selected = (
            [self._peers[o.strip().lower()] for o in target_orgs if o.strip().lower() in self._peers]
            if target_orgs is not None
            else list(self._peers.values())
        )
        all_hits: list[FedRAGHit] = []
        consulted_orgs: list[str] = []
        effective_scope = ClearanceScope.PUBLIC

        for peer in selected:
            consulted_orgs.append(peer.org_id)
            peer_scope = normalize_clearance_scope(peer.clearance_scope)
            if CLEARANCE_RANK[peer_scope] > CLEARANCE_RANK[effective_scope]:
                effective_scope = peer_scope
            hits = peer.retrieve_local(
                query=query,
                requester_org=requester_org,
                top_k=per_peer_k,
            )
            for hit in hits:
                hit_scope = normalize_clearance_scope(hit.clearance_scope)
                if CLEARANCE_RANK[hit_scope] > CLEARANCE_RANK[effective_scope]:
                    effective_scope = hit_scope
            all_hits.extend(hits)

        all_hits.sort(key=lambda h: h.score, reverse=True)
        winners = all_hits[: max(1, final_k)]
        policy = get_clearance_policy(effective_scope)
        merkle_root = (
            build_merkle_batch_root([h.custody_sha256 for h in winners]) if winners else "0" * 64
        )
        return {
            "query": query,
            "requester_org": requester_org.strip().lower(),
            "consulted_orgs": sorted(consulted_orgs),
            "effective_clearance_scope": effective_scope.value,
            "allow_cloud_egress": policy.allow_cloud_egress,
            "recommended_model": policy.primary_model,
            "custody_merkle_root": merkle_root,
            "contexts": [
                {
                    "org_id": h.org_id,
                    "jurisdiction": h.jurisdiction,
                    "doc_id": h.doc_id,
                    "title": h.title,
                    "snippet": h.snippet,
                    "score": h.score,
                    "source_url": h.source_url,
                    "clearance_scope": h.clearance_scope,
                    "custody_sha256": h.custody_sha256,
                }
                for h in winners
            ],
        }


def build_default_tri_national_fedrag() -> CrossAgencyFedRAGCoordinator:
    """Seed institutional British-Isles (`IE` · `NI` · `EN`) OSINT Datasite peers."""
    ga_peer = DatasiteRAGPeer(
        org_id="ga",
        jurisdiction="ireland",
        clearance_scope="public",
        documents=[
            FedRAGDocument(
                doc_id="ie-ncsc-vasp-001",
                title="An Garda Síochána & NCSC-IE Cross-Border Crypto Forensics",
                text=(
                    "Ireland enforces EU MiCA CASP authorization via the Central Bank of Ireland. "
                    "Cross-border cybercrime and road policing cooperation with PSNI operates under "
                    "the March 2026 Cork UK-Ireland Summit framework and Criminal Justice (Mutual Assistance) Act."
                ),
                source_url="https://www.centralbank.ie/",
                jurisdiction="ireland",
                clearance_scope="public",
            ),
            FedRAGDocument(
                doc_id="ie-a1-road-002",
                title="A1 / M1 Border Corridor Road Policing Coordination",
                text=(
                    "Joint Garda and PSNI road-safety initiatives along the Dublin-Belfast corridor "
                    "share aggregate collision-hotspot statistics without pooling raw driver telemetry."
                ),
                source_url="https://www.garda.ie/",
                jurisdiction="ireland",
                clearance_scope="public",
            ),
        ],
    )
    psni_peer = DatasiteRAGPeer(
        org_id="psni",
        jurisdiction="northern_ireland",
        clearance_scope="public",
        documents=[
            FedRAGDocument(
                doc_id="ni-octf-crypto-001",
                title="PSNI / OCTF Organised Crime & Asset Seizure Cooperation",
                text=(
                    "Northern Ireland applies UK POCA 2002 crypto-asset seizure provisions (ECCTA 2023) "
                    "alongside cross-border policing strategies with An Garda Síochána and NCA."
                ),
                source_url="https://www.octf.gov.uk/",
                jurisdiction="northern_ireland",
                clearance_scope="public",
            ),
        ],
    )
    met_peer = DatasiteRAGPeer(
        org_id="met",
        jurisdiction="uk",
        clearance_scope="public",
        documents=[
            FedRAGDocument(
                doc_id="uk-nca-fca-001",
                title="Met Police / NCA / FCA Financial Crime & Crypto Registration",
                text=(
                    "England and Wales enforce FCA Money Laundering Regulations registration for cryptoasset "
                    "firms and Economic Crime and Corporate Transparency Act 2023 recovery powers."
                ),
                source_url="https://www.fca.org.uk/",
                jurisdiction="uk",
                clearance_scope="public",
            ),
        ],
    )
    intel_peer = DatasiteRAGPeer(
        org_id="mi5_palace_barracks",
        jurisdiction="northern_ireland",
        clearance_scope="internal",
        documents=[
            FedRAGDocument(
                doc_id="ni-pb-oversight-001",
                title="Palace Barracks / UKIC Statutory Oversight Summary (INTERNAL)",
                text=(
                    "Air-gapped UKIC oversight guidance requires local Tier-3 Gemma 4 synthesis, "
                    "IPCO/ISC statutory basis logging, and GCHQ Stroom event-logging audit trails."
                ),
                source_url="https://www.gov.uk/government/organisations/mi5",
                jurisdiction="northern_ireland",
                clearance_scope="internal",
            ),
        ],
    )
    mod_peer = DatasiteRAGPeer(
        org_id="mod",
        jurisdiction="uk",
        clearance_scope="internal",
        documents=[
            FedRAGDocument(
                doc_id="uk-mod-hmgcc-001",
                title="UK MoD / HMGCC Air-Gapped Federated Assurance Note (INTERNAL)",
                text=(
                    "Federated model cards exported to GCHQ Bailo v2 record participating Datasites, "
                    "differential privacy epsilon expenditure, and Byzantine-robust aggregation rules."
                ),
                source_url="https://www.gov.uk/government/organisations/ministry-of-defence",
                jurisdiction="uk",
                clearance_scope="internal",
            ),
        ],
    )
    idf_peer = DatasiteRAGPeer(
        org_id="idf",
        jurisdiction="ireland",
        clearance_scope="internal",
        documents=[
            FedRAGDocument(
                doc_id="ie-idf-cyber-001",
                title="Irish Defence Forces Cyber Resilience Coordination (INTERNAL)",
                text=(
                    "Cross-departmental cyber-defence exercises exchange signed threat indicators "
                    "and aggregate resilience metrics via encrypted store-and-forward envelopes."
                ),
                source_url="https://www.military.ie/",
                jurisdiction="ireland",
                clearance_scope="internal",
            ),
        ],
    )
    return CrossAgencyFedRAGCoordinator(
        peers=[ga_peer, psni_peer, met_peer, intel_peer, mod_peer, idf_peer]
    )
