# CIANCHOSAINT — Federated RAG & Byzantine-Robust DP Federated Learning package.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""OpenMined-inspired FedRAG and offline DP/Byzantine-robust FL for `sruth/cianchosaint`."""

from .fedrag import (
    CrossAgencyFedRAGCoordinator,
    DatasiteRAGPeer,
    FedRAGDocument,
    FedRAGHit,
    build_default_tri_national_fedrag,
    deterministic_hash_embed,
    redact_sensitive_patterns,
)
from .fl_coordinator import (
    AgencyLocalDataset,
    AggregationStrategy,
    FederatedTrainingResult,
    FLRoundSummary,
    NumpyFederatedCoordinator,
    aggregate_fedavg,
    aggregate_multi_krum,
    aggregate_trimmed_mean,
)
from .privacy import (
    PrivacyBudgetAccountant,
    PrivacyBudgetExhaustedError,
    PrivacyLedgerEntry,
    add_gaussian_dp_noise,
    clip_l2_norm,
    compute_gaussian_epsilon,
)

__all__ = [
    "AgencyLocalDataset",
    "AggregationStrategy",
    "CrossAgencyFedRAGCoordinator",
    "DatasiteRAGPeer",
    "FLRoundSummary",
    "FedRAGDocument",
    "FedRAGHit",
    "FederatedTrainingResult",
    "NumpyFederatedCoordinator",
    "PrivacyBudgetAccountant",
    "PrivacyBudgetExhaustedError",
    "PrivacyLedgerEntry",
    "add_gaussian_dp_noise",
    "aggregate_fedavg",
    "aggregate_multi_krum",
    "aggregate_trimmed_mean",
    "build_default_tri_national_fedrag",
    "clip_l2_norm",
    "compute_gaussian_epsilon",
    "deterministic_hash_embed",
    "redact_sensitive_patterns",
]
