"""
Local file DLT sources for Crypteolas.

Provides ingestion for:
- Local workspace files
- Code repositories
- Documentation files
"""

from .file_watcher import (
    code_files_source,
    local_files_source,
    workspace_source,
)

__all__ = [
    "code_files_source",
    "local_files_source",
    "workspace_source",
]
