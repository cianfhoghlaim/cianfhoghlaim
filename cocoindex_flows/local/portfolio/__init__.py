"""Canonical `cocoindex_flows.portfolio` domain package (CV, credentials, artwork, academic history)."""

from __future__ import annotations

from . import academic_history, artwork, credentials, cv_segments
from .artwork import ArtworkChunk
from .artwork import app as artwork_embedding_app
from .credentials import CvCredentialChunk, cv_credentials_app
from .cv_segments import CVChunk
from .cv_segments import app as cv_embedding_app

__all__ = [
    "ArtworkChunk",
    "CVChunk",
    "CvCredentialChunk",
    "academic_history",
    "artwork",
    "artwork_embedding_app",
    "credentials",
    "cv_credentials_app",
    "cv_embedding_app",
    "cv_segments",
]
