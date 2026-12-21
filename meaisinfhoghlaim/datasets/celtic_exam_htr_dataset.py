"""Unified Tri-Corpus Celtic & Bilingual LC Exam HTR Dataset Builder.

Merges three handwritten corpora into one leakage-free multimodal HTR dataset under
`stedding/datasets/celtic_htr_v1/`:
  1. `lc_exam_ipad` (`ga` + `en`): Personal Leaving Certificate Mathematics & Computer
     Science Apple Pencil isolated-ink & full-context crops from `education_htr_aligned_regions`
     (with bilingual `bilingual_pair_id` alignment & configurable upsampling weight).
  2. `duchas_cbes` (`ga`): Irish handwritten manuscripts from Dúchas Bailiúchán na Scol
     (`duchas_images_htr_source` + `CaighdeanTransform`).
  3. `hidden_heritages` (`gd` + `ga`): Scottish Gaelic (`SA`/`SSS`, preserving grave
     accents `àèìòùÀÈÌÒÙ` and GOC orthography) & Irish (`CBE`) manuscript lines from
     `dlt_sources.cultural_heritage.hidden_heritages`.

Exports all 3 training formats in one pass:
  - Unsloth `FastVisionModel` Multimodal JSONL (`unsloth/{train,val,test}.jsonl`)
  - HuggingFace Parquet + MLCommons Croissant 1.0 JSON-LD (`huggingface/*.parquet`, `croissant.json`)
  - PyLaia classical line-HTR (`pylaia/{images/,train.txt,val.txt,test.txt,syms.txt}`)
"""

from __future__ import annotations

import hashlib
import json
import random
import time
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from PIL import Image

from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform
from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

IRISH_FADA_CHARS = frozenset("áéíóúÁÉÍÓÚ")
SCOTTISH_GRAVE_CHARS = frozenset("àèìòùÀÈÌÒÙ")
SEANCHLO_CHARS = frozenset("ḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊")


@dataclass(frozen=True)
class UnifiedHTRSample:
    sample_id: str
    group_key: str  # Leakage-free split key (script_id / volume_page / tale_id)
    source_corpus: str  # "lc_exam_ipad" | "duchas_cbes" | "hidden_heritages"
    language_code: str  # "ga" | "gd" | "en"
    subject_slug: str  # "mathematics" | "computer_science" | "folklore_manuscript"
    bilingual_pair_id: str
    image_path: str
    transcription: str
    diplomatic_transcription: str
    standardized_transcription: str
    prompt: str
    has_fada: bool
    has_scottish_grave: bool
    has_seanchlo: bool
    is_gold_verified: bool
    upsample_weight: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_unsloth_record(self) -> dict[str, Any]:
        return {
            "id": self.sample_id,
            "image_path": self.image_path,
            "transcription": self.transcription,
            "language_code": self.language_code,
            "source_corpus": self.source_corpus,
            "bilingual_pair_id": self.bilingual_pair_id,
            "conversations": [
                {"role": "user", "content": self.prompt},
                {"role": "assistant", "content": self.transcription},
            ],
            "metadata": {
                "subject_slug": self.subject_slug,
                "diplomatic_transcription": self.diplomatic_transcription,
                "standardized_transcription": self.standardized_transcription,
                "has_fada": self.has_fada,
                "has_scottish_grave": self.has_scottish_grave,
                "is_gold_verified": self.is_gold_verified,
                **self.metadata,
            },
        }


def _prompt_for_sample(language_code: str, source_corpus: str, subject_slug: str) -> str:
    if source_corpus == "lc_exam_ipad":
        if language_code == "ga":
            return (
                f"Transcribe the handwritten Leaving Certificate {subject_slug} response in Irish (Gaeilge). "
                "Preserve all síneadh fadas (á, é, í, ó, ú), mathematical LaTeX, and code syntax accurately."
            )
        return (
            f"Transcribe the handwritten Leaving Certificate {subject_slug} response in English. "
            "Preserve mathematical LaTeX steps and Python/CS code syntax accurately."
        )
    if language_code == "gd":
        return (
            "Transcribe the handwritten Scottish Gaelic (Gàidhlig) manuscript line accurately. "
            "Preserve all grave accents (à, è, ì, ò, ù) and Gaelic orthography."
        )
    return (
        "Transcribe the handwritten Irish (Gaeilge) manuscript text accurately. "
        "Preserve all síneadh fadas (á, é, í, ó, ú) and diplomatic characters."
    )


class UnifiedCelticHTRDatasetBuilder:
    """Builds the tri-corpus HTR dataset (Personal LC `ga`/`en` + Dúchas `ga` + Scottish Gaelic `gd`)."""

    def __init__(
        self,
        output_dir: Path | str | None = None,
        *,
        personal_lc_upsample_weight: int = 4,
        seed: int = 42,
    ) -> None:
        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else (resolve_stedding_root() / "datasets" / "celtic_htr_v1")
        )
        self.personal_lc_upsample_weight = max(1, int(personal_lc_upsample_weight))
        self.seed = seed
        self.caighdean = CaighdeanTransform()
        self.samples: list[UnifiedHTRSample] = []

        for sub in ("images", "unsloth", "huggingface", "pylaia/images"):
            (self.output_dir / sub).mkdir(parents=True, exist_ok=True)

    def _add_sample(
        self,
        *,
        sample_id: str,
        group_key: str,
        source_corpus: str,
        language_code: str,
        subject_slug: str,
        bilingual_pair_id: str,
        image_path: Path,
        transcription: str,
        is_gold_verified: bool,
        upsample_weight: int = 1,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        tx = unicodedata.normalize("NFC", (transcription or "").strip())
        if not tx or not image_path.is_file():
            return
        std_tx = self.caighdean.transform(tx).transformed if language_code == "ga" else tx
        self.samples.append(
            UnifiedHTRSample(
                sample_id=sample_id,
                group_key=group_key,
                source_corpus=source_corpus,
                language_code=language_code,
                subject_slug=subject_slug,
                bilingual_pair_id=bilingual_pair_id,
                image_path=str(image_path),
                transcription=tx,
                diplomatic_transcription=tx,
                standardized_transcription=std_tx,
                prompt=_prompt_for_sample(language_code, source_corpus, subject_slug),
                has_fada=any(c in IRISH_FADA_CHARS for c in tx),
                has_scottish_grave=any(c in SCOTTISH_GRAVE_CHARS for c in tx),
                has_seanchlo=any(c in SEANCHLO_CHARS for c in tx),
                is_gold_verified=is_gold_verified,
                upsample_weight=upsample_weight,
                metadata=metadata or {},
            )
        )

    def ingest_lc_exam_regions(
        self,
        db_path: Path | None = None,
        *,
        include_unverified_drafts: bool = True,
    ) -> int:
        """Ingest personal bilingual LC Math & CS handwriting crops from `education_htr_aligned_regions`."""
        target_db = db_path or (resolve_stedding_root() / "lakehouse" / "education_annotated.duckdb")
        if not target_db.is_file():
            return 0
        before = len(self.samples)
        con = duckdb.connect(str(target_db), read_only=True)
        try:
            tbls = {
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
            if "education_htr_aligned_regions" not in tbls:
                return 0
            rows = con.execute(
                """
                SELECT region_id, script_id, bilingual_pair_id, subject_slug, exam_year,
                       language_code, page_number, question_id, isolated_ink_crop_path,
                       full_context_crop_path, vlm_draft_transcript, gold_transcript, hitl_status
                FROM education_htr_aligned_regions
                """
            ).fetchall()
        finally:
            con.close()

        for (
            region_id, script_id, pair_id, subj, year, lang, page_num, qid,
            ink_path_s, full_path_s, draft_tx, gold_tx, status,
        ) in rows:
            is_gold = status == "approved" and bool((gold_tx or "").strip())
            if not is_gold and not include_unverified_drafts:
                continue
            tx = (gold_tx or draft_tx or "").strip()
            if not tx:
                continue
            for variant, img_s in (("ink", ink_path_s), ("ctx", full_path_s)):
                img_p = Path(str(img_s or ""))
                if not img_p.is_file():
                    continue
                self._add_sample(
                    sample_id=f"lc_{region_id}_{variant}",
                    group_key=f"lc:{script_id}",
                    source_corpus="lc_exam_ipad",
                    language_code=str(lang or "ga"),
                    subject_slug=str(subj or "mathematics"),
                    bilingual_pair_id=str(pair_id or ""),
                    image_path=img_p,
                    transcription=tx,
                    is_gold_verified=is_gold,
                    upsample_weight=self.personal_lc_upsample_weight,
                    metadata={"exam_year": int(year), "page_number": int(page_num), "question_id": str(qid), "crop_variant": variant},
                )
        return len(self.samples) - before

    def ingest_duchas_irish(self, *, max_pages: int = 24, use_local_scrapes: bool = True) -> int:
        """Ingest Irish (`ga`) handwritten manuscript pages from Dúchas CBES."""
        from dlt_sources.cultural_heritage._duchas_corpus_helpers import (
            render_synthetic_manuscript_png,
        )
        from dlt_sources.cultural_heritage.duchas_images_htr import duchas_images_htr_source

        before = len(self.samples)
        src = duchas_images_htr_source(
            collection="cbes",
            max_pages=max_pages,
            download_images=True,
            use_local_scrapes=use_local_scrapes,
            image_output_dir=self.output_dir / "images",
        )
        for rec in list(src.resources["manuscript_pages_htr"])[:max_pages]:
            vol = str(rec.get("volume_number", "0"))
            pid = str(rec.get("page_id", "0"))
            tx = str(rec.get("transcription_text") or "").strip()
            if not tx:
                continue
            img_p = Path(str(rec.get("image_path") or ""))
            if not img_p.is_file():
                img_p = self.output_dir / "images" / f"duchas_{vol}_{pid}.png"
                img_p.write_bytes(render_synthetic_manuscript_png([ln for ln in tx.splitlines() if ln.strip()]))
            self._add_sample(
                sample_id=f"duchas_{vol}_{pid}",
                group_key=f"duchas:{vol}:{pid}",
                source_corpus="duchas_cbes",
                language_code="ga",
                subject_slug="folklore_manuscript",
                bilingual_pair_id="",
                image_path=img_p,
                transcription=tx,
                is_gold_verified=True,
                upsample_weight=1,
                metadata={"county": str(rec.get("county") or ""), "collection": str(rec.get("collection") or "cbes")},
            )
        return len(self.samples) - before

    def ingest_hidden_heritages_ga_gd(
        self,
        *,
        languages: tuple[str, ...] = ("gd", "ga"),
        max_tales_per_lang: int = 24,
        use_local_scrapes: bool = True,
    ) -> int:
        """Ingest Scottish Gaelic (`gd` SA/SSS) & Irish (`ga` CBE) manuscript lines from Hidden Heritages."""
        from dlt_sources.cultural_heritage._duchas_corpus_helpers import (
            render_synthetic_manuscript_png,
        )
        from dlt_sources.cultural_heritage.hidden_heritages import hidden_heritages_source

        before = len(self.samples)
        for lang in languages:
            src = hidden_heritages_source(
                language=lang,
                max_tales=max_tales_per_lang,
                use_local_scrapes=use_local_scrapes,
            )
            lines_res = src.resources.get("manuscript_lines")
            if lines_res is None:
                continue
            for idx, ln in enumerate(list(lines_res)):
                line_id = str(ln.get("line_id") or f"hh_{lang}_{idx:04d}")
                tale_id = str(ln.get("tale_id") or line_id)
                tx = str(ln.get("diplomatic_text") or ln.get("text") or "").strip()
                if not tx:
                    continue
                img_p = self.output_dir / "images" / f"hh_{lang}_{line_id}.png"
                if not img_p.is_file():
                    img_p.write_bytes(render_synthetic_manuscript_png([tx]))
                self._add_sample(
                    sample_id=f"hh_{lang}_{line_id}",
                    group_key=f"hh:{tale_id}",
                    source_corpus="hidden_heritages",
                    language_code=lang,
                    subject_slug="folklore_manuscript",
                    bilingual_pair_id="",
                    image_path=img_p,
                    transcription=tx,
                    is_gold_verified=True,
                    upsample_weight=1,
                    metadata={"tale_id": tale_id, "collection": str(ln.get("collection") or "")},
                )
        return len(self.samples) - before

    def split_leakage_free(self) -> dict[str, list[UnifiedHTRSample]]:
        """Group by `group_key` so pages/scripts never leak across train/val/test, upsampling train LC only."""
        by_group: dict[str, list[UnifiedHTRSample]] = {}
        for s in self.samples:
            by_group.setdefault(s.group_key, []).append(s)

        groups = sorted(by_group.keys())
        rng = random.Random(self.seed)
        rng.shuffle(groups)

        n = len(groups)
        if n <= 2:
            train_g, val_g, test_g = groups, [], []
        else:
            n_train = max(1, round(n * 0.8))
            n_val = max(1, round(n * 0.1)) if n >= 3 else 0
            if n_train + n_val >= n:
                n_train = max(1, n - 2)
                n_val = 1
            train_g = groups[:n_train]
            val_g = groups[n_train : n_train + n_val]
            test_g = groups[n_train + n_val :]

        train_samples: list[UnifiedHTRSample] = []
        for g in train_g:
            for s in by_group[g]:
                for rep in range(s.upsample_weight):
                    if rep == 0:
                        train_samples.append(s)
                    else:
                        train_samples.append(
                            UnifiedHTRSample(
                                **{**asdict(s), "sample_id": f"{s.sample_id}_up{rep}"}
                            )
                        )
        val_samples = [s for g in val_g for s in by_group[g]]
        test_samples = [s for g in test_g for s in by_group[g]]
        return {"train": train_samples, "val": val_samples, "test": test_samples}

    def export_all(self) -> dict[str, Any]:
        """Export Unsloth JSONL + HuggingFace Parquet/Croissant 1.0 + PyLaia line crops."""
        t0 = time.monotonic()
        splits = self.split_leakage_free()

        # 1. Unsloth Vision JSONL
        unsloth_paths: dict[str, str] = {}
        for split_name, items in splits.items():
            out_jsonl = self.output_dir / "unsloth" / f"{split_name}.jsonl"
            lines = [json.dumps(s.to_unsloth_record(), ensure_ascii=False) for s in items]
            out_jsonl.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
            unsloth_paths[split_name] = str(out_jsonl)

        # 2. HuggingFace Parquet + MLCommons Croissant 1.0 JSON-LD
        hf_paths: dict[str, str] = {}
        hf_split_map = {"train": "train", "val": "validation", "test": "test"}
        schema = pa.schema(
            [
                ("sample_id", pa.string()),
                ("group_key", pa.string()),
                ("source_corpus", pa.string()),
                ("language_code", pa.string()),
                ("subject_slug", pa.string()),
                ("bilingual_pair_id", pa.string()),
                ("image_path", pa.string()),
                ("text", pa.string()),
                ("diplomatic_transcription", pa.string()),
                ("standardized_transcription", pa.string()),
                ("has_fada", pa.bool_()),
                ("has_scottish_grave", pa.bool_()),
                ("is_gold_verified", pa.bool_()),
            ]
        )
        for split_name, items in splits.items():
            hf_name = hf_split_map[split_name]
            pq_path = self.output_dir / "huggingface" / f"{hf_name}.parquet"
            rows_dict = {
                "sample_id": [s.sample_id for s in items],
                "group_key": [s.group_key for s in items],
                "source_corpus": [s.source_corpus for s in items],
                "language_code": [s.language_code for s in items],
                "subject_slug": [s.subject_slug for s in items],
                "bilingual_pair_id": [s.bilingual_pair_id for s in items],
                "image_path": [s.image_path for s in items],
                "text": [s.transcription for s in items],
                "diplomatic_transcription": [s.diplomatic_transcription for s in items],
                "standardized_transcription": [s.standardized_transcription for s in items],
                "has_fada": [s.has_fada for s in items],
                "has_scottish_grave": [s.has_scottish_grave for s in items],
                "is_gold_verified": [s.is_gold_verified for s in items],
            }
            pq.write_table(pa.Table.from_pydict(rows_dict, schema=schema), pq_path)
            hf_paths[hf_name] = str(pq_path)

        croissant = {
            "@context": {"@language": "en", "@vocab": "https://schema.org/", "cr": "http://mlcommons.org/croissant/"},
            "@type": "sc:Dataset",
            "name": "cianfhoghlaim-celtic-exam-htr-v1",
            "description": "Unified Irish (ga), Scottish Gaelic (gd), and bilingual Leaving Certificate Mathematics/CS (ga/en) HTR dataset.",
            "conformsTo": "http://mlcommons.org/croissant/1.0",
            "datePublished": datetime.now(UTC).isoformat(),
            "inLanguage": ["ga", "gd", "en"],
            "distribution": [
                {
                    "@type": "cr:FileObject",
                    "@id": f"parquet-{k}",
                    "name": Path(p).name,
                    "contentUrl": Path(p).name,
                    "encodingFormat": "application/vnd.apache.parquet",
                }
                for k, p in hf_paths.items()
            ],
        }
        croissant_path = self.output_dir / "huggingface" / "croissant.json"
        croissant_path.write_text(json.dumps(croissant, indent=2, ensure_ascii=False), encoding="utf-8")

        # 3. PyLaia classical line-HTR exports (64px-height PNGs + syms.txt)
        pylaia_dir = self.output_dir / "pylaia"
        charset: set[str] = set()
        for split_name, items in splits.items():
            txt_lines: list[str] = []
            for s in items:
                src_img = Path(s.image_path)
                dst_img = pylaia_dir / "images" / f"{s.sample_id}.png"
                if src_img.is_file() and not dst_img.exists():
                    with Image.open(src_img).convert("RGB") as im:
                        new_w = max(32, round(im.width * (64.0 / max(1, im.height))))
                        im.resize((min(new_w, 2048), 64), Image.Resampling.BILINEAR).save(dst_img, format="PNG")
                clean_line = " ".join(s.transcription.splitlines()).strip()
                charset.update(clean_line)
                txt_lines.append(f"images/{dst_img.name} {clean_line}")
            (pylaia_dir / f"{split_name}.txt").write_text("\n".join(txt_lines) + ("\n" if txt_lines else ""), encoding="utf-8")

        syms = ["<ctc>", "<space>", *sorted(c for c in charset if c != " ")]
        syms_path = pylaia_dir / "syms.txt"
        syms_path.write_text("\n".join(f"{sym} {idx}" for idx, sym in enumerate(syms)) + "\n", encoding="utf-8")

        by_corpus = Counter(s.source_corpus for s in self.samples)
        by_lang = Counter(s.language_code for s in self.samples)

        RunLineageRecorder().record_file_processing(
            pipeline_stage="celtic_exam_htr_dataset_builder",
            source_path=str(self.output_dir),
            source_sha256=hashlib.sha256(f"{len(self.samples)}:{dict(by_lang)}".encode()).hexdigest(),
            status="completed",
            jurisdiction="IE,SC",
            subject_slug="gaeilge,gaidhlig,mathematics,computer_science",
            converter_or_baml_fn="UnifiedCelticHTRDatasetBuilder.export_all",
            duration_ms=round((time.monotonic() - t0) * 1000.0, 2),
            output_table="celtic_htr_v1",
            rows_emitted=sum(len(v) for v in splits.values()),
        )

        return {
            "ok": True,
            "output_dir": str(self.output_dir),
            "unique_samples": len(self.samples),
            "split_counts": {k: len(v) for k, v in splits.items()},
            "by_corpus": dict(by_corpus),
            "by_language": dict(by_lang),
            "unsloth_paths": unsloth_paths,
            "huggingface_paths": hf_paths,
            "croissant_path": str(croissant_path),
            "pylaia_syms_path": str(syms_path),
        }


__all__ = ["UnifiedCelticHTRDatasetBuilder", "UnifiedHTRSample"]
