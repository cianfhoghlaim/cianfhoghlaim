"""Local M4 Max Unsloth Gemma 4 Vision QLoRA Trainer for Unified Celtic & LC Exam HTR.

Builds/validates the tri-corpus HTR dataset (`stedding/datasets/celtic_htr_v1/`: Personal
bilingual LC Math/CS `ga`+`en` + Dúchas Irish `ga` + Hidden Heritages Scottish Gaelic `gd`),
computes CER / WER / Diacritic-Fada Recall, and runs local M4 Max `FastVisionModel` QLoRA
(`unsloth/gemma-4-E4B-it` lightweight or `unsloth/gemma-4-26B-A4B-it` primary).

Usage:
    uv run python scripts/train_irish_htr_gemma4.py --build-dataset --dry-run
    uv run python scripts/train_irish_htr_gemma4.py --lightweight --epochs 3
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from meaisinfhoghlaim.datasets.celtic_exam_htr_dataset import (  # noqa: E402
    IRISH_FADA_CHARS,
    SCOTTISH_GRAVE_CHARS,
    UnifiedCelticHTRDatasetBuilder,
)
from meaisinfhoghlaim.training.local.unsloth_config import UnslothConfig  # noqa: E402
from observability.run_lineage import resolve_stedding_root  # noqa: E402

DIACRITIC_CHARS = IRISH_FADA_CHARS | SCOTTISH_GRAVE_CHARS


def _levenshtein(seq_a: list[str], seq_b: list[str]) -> int:
    if len(seq_a) < len(seq_b):
        seq_a, seq_b = seq_b, seq_a
    if not seq_b:
        return len(seq_a)
    prev = list(range(len(seq_b) + 1))
    for i, ca in enumerate(seq_a, 1):
        curr = [i]
        for j, cb in enumerate(seq_b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def evaluate_htr_cer_wer_fada(predictions: list[str], references: list[str]) -> dict[str, float]:
    """Compute Character Error Rate (CER), Word Error Rate (WER), and Irish/Scottish Diacritic Recall."""
    total_chars = 0
    char_edits = 0
    total_words = 0
    word_edits = 0
    ref_diacritics = 0
    matched_diacritics = 0

    for pred, ref in zip(predictions, references, strict=False):
        p = unicodedata.normalize("NFC", pred or "").strip()
        r = unicodedata.normalize("NFC", ref or "").strip()
        total_chars += max(1, len(r))
        char_edits += _levenshtein(list(p), list(r))
        r_words = r.split()
        p_words = p.split()
        total_words += max(1, len(r_words))
        word_edits += _levenshtein(p_words, r_words)

        r_diac = [c for c in r if c in DIACRITIC_CHARS]
        p_diac = [c for c in p if c in DIACRITIC_CHARS]
        ref_diacritics += len(r_diac)
        p_pool = list(p_diac)
        for ch in r_diac:
            if ch in p_pool:
                matched_diacritics += 1
                p_pool.remove(ch)

    cer = round(char_edits / max(1, total_chars), 4)
    wer = round(word_edits / max(1, total_words), 4)
    diacritic_recall = round(matched_diacritics / ref_diacritics, 4) if ref_diacritics > 0 else 1.0
    return {
        "cer": cer,
        "wer": wer,
        "diacritic_fada_recall": diacritic_recall,
        "evaluated_pairs": len(references),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unified Celtic & LC Exam HTR Dataset + Gemma 4 Vision QLoRA Trainer")
    parser.add_argument("--dataset-dir", type=Path, default=resolve_stedding_root() / "datasets" / "celtic_htr_v1")
    parser.add_argument("--output-dir", type=Path, default=resolve_stedding_root() / "models" / "adapters" / "celtic-exam-htr-gemma4")
    parser.add_argument("--build-dataset", action="store_true", help="Rebuild tri-corpus dataset before training")
    parser.add_argument("--upsample-lc", type=int, default=4, help="Training upsample weight for personal LC exam crops")
    parser.add_argument("--lightweight", action="store_true", help="Target unsloth/gemma-4-E4B-it instead of 26B-A4B")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true", help="Validate dataset & config without GPU training")
    parser.add_argument("--smoke-test", action="store_true", help="Verify trainer initialization & 1-step readiness")
    args = parser.parse_args(argv)

    result: dict[str, Any] = {}
    if args.build_dataset or not (args.dataset_dir / "unsloth" / "train.jsonl").is_file():
        builder = UnifiedCelticHTRDatasetBuilder(
            output_dir=args.dataset_dir,
            personal_lc_upsample_weight=args.upsample_lc,
        )
        builder.ingest_lc_exam_regions(include_unverified_drafts=True)
        builder.ingest_duchas_irish(max_pages=16, use_local_scrapes=True)
        builder.ingest_hidden_heritages_ga_gd(languages=("gd", "ga"), max_tales_per_lang=16, use_local_scrapes=True)
        result["dataset"] = builder.export_all()

    config = UnslothConfig.for_celtic_exam_htr(
        dataset_path=str(args.dataset_dir / "unsloth"),
        output_dir=str(args.output_dir),
        lightweight=args.lightweight,
        epochs=args.epochs,
    )
    result["training_config"] = {
        "model_name": config.model_name,
        "dataset_path": config.dataset_path,
        "output_dir": config.output_dir,
        "lora_r": config.lora.r,
        "lora_alpha": config.lora.lora_alpha,
        "epochs": config.training.num_train_epochs,
        "dry_run": args.dry_run,
    }

    if args.dry_run:
        result["status"] = "dry_run_validated"
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    from meaisinfhoghlaim.training.local.unsloth_trainer import UnslothTrainer

    trainer = UnslothTrainer(config)
    if args.smoke_test:
        result["status"] = "smoke_test_ready"
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    trainer.train()
    trainer.save_adapter(str(args.output_dir))
    result["status"] = "trained"
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
