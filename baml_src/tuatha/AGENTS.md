# `baml_src/media/` — Multimodal Broadcast, Descriptors, Diagrams & ANAM BAML Schemas

> Domain-organized multimodal BAML schemas for TG4 + Foghlaim broadcast classification, description-only (`shippable = false`) reference-corpus descriptors, FIBO 2D syllabus diagrams, and Tuatha ANAM particle mapping.

## Subdirectory Layout

| Subdirectory | Files | Purpose |
|:--|:--|:--|
| [`broadcast/`](broadcast/) | [`tg4_classification.baml`](broadcast/tg4_classification.baml) | `ClassifyTg4Episode`, `ExtractSpeakerLineup`, `ExtractWorksheetAnswers`, `AuditTranscriptQuality` |
| [`descriptors/`](descriptors/) | `animation_descriptor.baml`, `comic_descriptor.baml`, `comic_scholarship.baml`, `gameplay_descriptor.baml`, `official_document_descriptor.baml`, `prose_descriptor.baml`, `wheel_of_time.baml` | 7-axis description-only (`shippable = false`) reference-corpus extractors |
| [`diagrams_patterns/`](diagrams_patterns/) | `extract_design_pattern.baml`, `extract_syllabus_diagram.baml` | FIBO 2D educational diagram configs & gameplay design patterns |
| [`power_anam/`](power_anam/) | `media_power_system.baml`, `tuatha_media_intel.baml`, `xmen_scene.baml` | Cross-media `MediaPowerDescriptor`, Tuatha ANAM particle mapping, and `ExtractXmenScene` |

## Python Compatibility Bridge (`baml_src.media`)

[`__init__.py`](__init__.py) (along with [`prose_descriptor.py`](prose_descriptor.py) and [`official_document_descriptor.py`](official_document_descriptor.py)) re-exports the compiled `baml_client` functions and Pydantic types so legacy imports (`from baml_src.media import ClassifyTg4Episode`, etc.) resolve seamlessly.

## Quick start

```bash
mise run baml:generate
mise run core:lint:baml
```

## Skill pointers

| Skill | When to load |
|:--|:--|
| [`baml`](../../.agents/skills/baml/SKILL.md) | BAML authoring + testing patterns |
| [`media-intel`](../../.agents/skills/media-intel/SKILL.md) | Description-only (`shippable = false`) reference-corpus invariants |
| [`centralized-registry`](../../.agents/skills/centralized-registry/SKILL.md) | `MODEL_REGISTRY` routing contract |
