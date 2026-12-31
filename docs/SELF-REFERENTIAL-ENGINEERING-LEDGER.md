# Self-Referential Engineering Ledger (`cianfhoghlaim`)

> **Auto-generated:** `2026-12-28T18:22:20Z` · **Privacy posture:** `zero_egress_sanitized` (raw transcripts remain air-gapped in `stedding/dev_telemetry/`).
>
> Captures transferable lessons from our own **PRIMM** (`PREDICT` → `INVESTIGATE` → `MODIFY` → `RUN` → `MAKE`) and **5-Rung Evidence Ladder** development loop — eliminating manual README/doc updates and lookup prompting.

## Summary Metrics

- **Episodes tracked:** `0`
- **Plan revisions captured:** `0`
- **Verification attestations:** `0`
- **Transferable learning outcomes:** `5`

## Transferable Learning Outcomes by Directory

| Directory | PRIMM | Evidence Rung | Pitfall Observed | Corrective Pattern |
|:--|:--|:--|:--|:--|
| `web/apps/cianfhoghlaim-nua` | `MAKE` | `RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED` | Installing @tanstack/* packages without wiring plugins/hooks leaves apps on imperative SPA routing and manual URLSearchParams. | Wire Zod-validated search params, Query options, TanStack DB live collections, Virtualized Table, Pacer, Hotkeys, Ranger, Form, Store, AI, Devtools, and Intent together. |
| `packages/codeolas` | `MAKE` | `RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED` | Channel-only Atom feeds miss landmark single conference talks and fail when yt-dlp is absent in CI. | Use kind: youtube_video with 3-stage pure-HTTP transcript cascade (companion transcript_url -> watch-page captions XML -> optional yt-dlp VTT). |
| `cocoindex_flows/local` | `MAKE` | `RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED` | Legacy walk_dir(refresh_interval=...) fails CocoIndex 1.4 R6 API scan. | Use _shared/live.py live_walk(), __coco_memo_type_id__, and App.update(component_selector=...) for targeted incremental updates. |
| `.agents/hooks` | `MAKE` | `RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED` | Running LLMs or embeddings synchronously inside Antigravity hooks stalls tool loops and risks egressing stedding/ context. | Keep hooks O(1) (<150 ms), fail-open, raw telemetry air-gapped in stedding/dev_telemetry/, and Pydantic v2 + HF Transformers synthesis pinned to Tier-3 local Gemma 4 (:8888). |
| `bonneagar/pangolin` | `MAKE` | `RUNG_5_GITOPS_PRODUCTION_ATTESTED` | docker compose up alone on arm1-oci produces 404/502 because newt mounts no Docker socket. | Always enforce the 4-gate Pangolin deploy invariant: preflight, newt_default healthy, flat placeholder apply-blueprint.sh, and live HTTPS non-404/502 probe. |
