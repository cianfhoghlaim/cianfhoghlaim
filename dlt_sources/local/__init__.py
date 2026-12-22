"""
Author Archive dlt source package.

Ingest, extract, and index personal-archive trees under `leabharlann/`:

1. `cianfhoghlaim.dlt.leabharlann.university_of_galway_source` —
   `leabharlann/ollscoil_na_gaillimhe/` (renamed from the old
   `author_cian_deacy_lyons_…/university_of_galway/`).
2. `cianfhoghlaim.dlt.leabharlann.gemini_deep_research_source` —
   `leabharlann/gemini_deep_research/`.
3. `cianfhoghlaim.dlt.leabharlann.google_takeout_source` —
   `Takeout/<account_label>/` (per-account, configured via YAML).
4. `cianfhoghlaim.dlt.leabharlann.leabharlann_books_source` —
   `leabharlann/{gaeilge,aigne}/` with EPUB support + preview pairing.
5. `cianfhoghlaim.dlt.leabharlann.zotero_source` —
   `leabharlann/zotero/` (real Zotero storage format with arxiv IDs).
6. `cianfhoghlaim.dlt.leabharlann.takeout_v1_source` —
   `stedding/Takeout/` (single- or multi-account auto-discovery).
7. `cianfhoghlaim.dlt.leabharlann.email_inbox_source` —
   `/srv/mailcow-exports/*.mbox` (the 4-account email-inbox pipeline).

Reference: openspec/changes/leabharlann-cocoindex-v1/
            (supersedes author-archive-gemini-and-uos-ingestion)
            + openspec/changes/2026-06-29-leabharlann-email-inbox-pipeline/
"""

from ._ai_provider_parsers import (
    GEMINI_MAX_UPLOAD_BYTES,
    ExportVerificationReceipt,
    compute_sha256,
    parse_anthropic_export,
    parse_developer_api_dump,
    parse_openai_export,
    verify_export_archive,
)
from ._epub_extractor import EBOOKLIB_AVAILABLE, extract_epub_chapters
from ._scanner import (
    DEFAULT_FILE_TYPE_EXTENSIONS,
    DEFAULT_SKIP_PATTERNS,
    FileHashTracker,
    PathGrammar,
    compute_file_hash,
    detect_domain,
    detect_language,
    detect_subject,
    extract_content,
    extract_course_code,
    get_document_metadata,
    get_file_type,
    requires_handwriting_ocr,
    scan_directory,
    should_skip_file,
)
from ._takeout_paths import (
    DEFAULT_TAKEOUT_DOMAINS,
    TakeoutAccountConfig,
    TakeoutAccounts,
    load_takeout_accounts,
)
from .ai_provider_exports import (
    DEFAULT_AI_EXPORTS_DUCKDB,
    DEFAULT_AI_EXPORTS_ROOT,
    SUPPORTED_PROVIDERS,
    ai_provider_exports_source,
    create_ai_provider_exports_pipeline,
)
from .email_inbox import (
    DEFAULT_MBOX_ROOT,
    build_thread_rows,
    build_threads,
    create_email_inbox_pipeline,
    detect_legal_flag,
    email_inbox_source,
    iter_message_meta,
    normalise_subject,
    year_from_mbox_filename,
)
from .external_drives import (
    ExternalDriveEntry,
    ExternalDrivesConfig,
    create_external_drives_pipeline,
    external_drives_source,
    load_external_drives_config,
    resolve_drive_entry,
    sync_external_drive_to_gdrive,
    verify_external_drive_on_gdrive,
)
from .gemini_deep_research import (
    DEFAULT_GEMINI_PATH,
    GEMINI_DOMAINS,
    create_gemini_pipeline,
    gemini_deep_research_source,
    run_gemini_ingestion,
)
from .google_takeout import (
    DEFAULT_ACCOUNTS_PATH,
    create_takeout_pipeline,
    google_takeout_source,
    phase2_gmail_export,
    phase2_oauth_drive_export,
)
from .leabharlann_books import (
    BOOK_SUBJECTS,
    DEFAULT_LEABHARLANN_ROOT,
    create_leabharlann_books_pipeline,
    leabharlann_books_source,
)
from .previews import find_preview_for, iter_books_with_previews
from .takeout_v1 import (
    _KNOWN_PRODUCTS,
    DEFAULT_TAKEOUT_ROOT,
    _detect_account_label,
    create_takeout_v1_pipeline,
    takeout_v1_source,
)
from .university_of_galway import (
    DEFAULT_UOG_PATH,
    create_uog_pipeline,
    run_uog_ingestion,
    university_of_galway_source,
)
from .zotero import (
    DEFAULT_ZOTERO_ROOT,
    create_zotero_pipeline,
    zotero_source,
)

__all__ = [
    # Leabharlann books (new in leabharlann-cocoindex-v1)
    "BOOK_SUBJECTS",
    # Google Takeout (legacy per-account YAML)
    "DEFAULT_ACCOUNTS_PATH",
    "DEFAULT_AI_EXPORTS_DUCKDB",
    # AI Provider Exports (OpenAI & Anthropic)
    "DEFAULT_AI_EXPORTS_ROOT",
    # Scanner
    "DEFAULT_FILE_TYPE_EXTENSIONS",
    # Gemini Deep Research (renamed location)
    "DEFAULT_GEMINI_PATH",
    "DEFAULT_LEABHARLANN_ROOT",
    # Email inbox (new in 2026-06-29-leabharlann-email-inbox-pipeline)
    "DEFAULT_MBOX_ROOT",
    "DEFAULT_SKIP_PATTERNS",
    # Takeout config (legacy + v1)
    "DEFAULT_TAKEOUT_DOMAINS",
    # Takeout v1 (new in leabharlann-cocoindex-v1)
    "DEFAULT_TAKEOUT_ROOT",
    # University of Galway (renamed location)
    "DEFAULT_UOG_PATH",
    # Zotero (new in leabharlann-cocoindex-v1)
    "DEFAULT_ZOTERO_ROOT",
    # EPUB + previews helpers
    "EBOOKLIB_AVAILABLE",
    "GEMINI_DOMAINS",
    "GEMINI_MAX_UPLOAD_BYTES",
    "SUPPORTED_PROVIDERS",
    "_KNOWN_PRODUCTS",
    "ExportVerificationReceipt",
    # General Raw External Hard Drives (zero-local-copy -> Google Drive rclone)
    "ExternalDriveEntry",
    "ExternalDrivesConfig",
    "FileHashTracker",
    "PathGrammar",
    "TakeoutAccountConfig",
    "TakeoutAccounts",
    "_detect_account_label",
    "ai_provider_exports_source",
    "build_thread_rows",
    "build_threads",
    "compute_file_hash",
    "compute_sha256",
    "create_ai_provider_exports_pipeline",
    "create_email_inbox_pipeline",
    "create_external_drives_pipeline",
    "create_gemini_pipeline",
    "create_leabharlann_books_pipeline",
    "create_takeout_pipeline",
    "create_takeout_v1_pipeline",
    "create_uog_pipeline",
    "create_zotero_pipeline",
    "detect_domain",
    "detect_language",
    "detect_legal_flag",
    "detect_subject",
    "email_inbox_source",
    "external_drives_source",
    "extract_content",
    "extract_course_code",
    "extract_epub_chapters",
    "find_preview_for",
    "gemini_deep_research_source",
    "get_document_metadata",
    "get_file_type",
    "google_takeout_source",
    "iter_books_with_previews",
    "iter_message_meta",
    "leabharlann_books_source",
    "load_external_drives_config",
    "load_takeout_accounts",
    "normalise_subject",
    "parse_anthropic_export",
    "parse_developer_api_dump",
    "parse_openai_export",
    "phase2_gmail_export",
    "phase2_oauth_drive_export",
    "requires_handwriting_ocr",
    "resolve_drive_entry",
    "run_gemini_ingestion",
    "run_uog_ingestion",
    "scan_directory",
    "should_skip_file",
    "sync_external_drive_to_gdrive",
    "takeout_v1_source",
    "university_of_galway_source",
    "verify_export_archive",
    "verify_external_drive_on_gdrive",
    "year_from_mbox_filename",
    "zotero_source",
]
