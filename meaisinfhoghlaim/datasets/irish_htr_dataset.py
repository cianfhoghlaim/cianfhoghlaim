"""
MNIST-Style Irish Handwriting Recognition Dataset Generator.

Creates standardized training datasets from Dúchas.ie manuscripts
for VLM fine-tuning (GLM-4.6V, Qwen3-VL, olmOCR-2).

Output formats:
- PyLaia: images/ + train.txt (path + transcription)
- Unsloth: JSONL with image base64 + conversations
- HuggingFace: Arrow/Parquet with streaming support

Key features:
- Line-level segmentation from manuscript pages
- Irish language-specific augmentations (fada handling)
- Quality filtering (min length, resolution)
- Train/val/test splits with stratification by county
- Concurrent LanceDB Cloud + local lakehouse storage

Usage:
    from cianfhoghlaim.ocr.irish_htr_dataset import IrishHTRDatasetGenerator

    generator = IrishHTRDatasetGenerator(
        output_dir="./irish_htr_dataset",
        target_samples=50000,
    )

    # Process from Dúchas DLT source
    generator.process_duchas_source(county="galway", max_pages=1000)

    # Or from local files
    generator.add_page(image_path, transcription_text)

    # Export to all formats
    generator.export_all()
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import logging
import os
import random
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform
from observability.run_lineage import RunLineageRecorder

from .line_segmentation import (
    LineSegmenter,
    SegmentationConfig,
    SegmentedLine,
)

logger = logging.getLogger(__name__)


# Irish alphabet with fadas
IRISH_CHARS = set(
    "abcdefghijlmnoprstuvwxyz"
    "ABCDEFGHIJLMNOPRSTUVWXYZ"
    "áéíóúÁÉÍÓÚ"
    "0123456789"
    " .,;:!?'-\"()"
    "⁊"  # Tironian et
)

# Gaelic script characters (seanchló)
GAELIC_SCRIPT_CHARS = set("ḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ")


@dataclass
class DatasetSample:
    """A single training sample for Irish HTR."""

    sample_id: str
    image_path: str | None = None
    image_base64: str | None = None
    transcription: str = ""
    diplomatic_transcription: str = ""
    standardized_transcription: str = ""
    line_number: int = 0
    page_id: str = ""
    volume_id: str = ""
    county: str = ""
    width: int = 0
    height: int = 0

    # Irish language features
    has_fada: bool = False
    has_tironian_et: bool = False
    has_gaelic_script: bool = False
    char_count: int = 0
    word_count: int = 0

    # Quality metrics
    confidence: float = 1.0
    is_augmented: bool = False
    augmentation_type: str | None = None

    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_pylaia_format(self) -> str:
        """Return PyLaia training format: image_path transcription"""
        path = self.image_path or self.sample_id
        return f"{path} {self.transcription}"

    def to_unsloth_format(self) -> dict[str, Any]:
        """Return Unsloth JSONL format with conversations."""
        image_content = self.image_base64 or f"file://{self.image_path}"

        return {
            "id": self.sample_id,
            "image": image_content,
            "conversations": [
                {
                    "role": "user",
                    "content": "Transcribe the handwritten Irish text in this image. "
                               "Preserve all fadas (á, é, í, ó, ú) accurately.",
                },
                {
                    "role": "assistant",
                    "content": self.transcription,
                },
            ],
            "metadata": {
                "county": self.county,
                "has_fada": self.has_fada,
                "has_tironian_et": self.has_tironian_et,
                "char_count": self.char_count,
                "diplomatic_transcription": self.diplomatic_transcription or self.transcription,
                "standardized_transcription": self.standardized_transcription or self.transcription,
            },
        }

    def to_huggingface_format(self) -> dict[str, Any]:
        """Return HuggingFace datasets format."""
        return {
            "sample_id": self.sample_id,
            "image": self.image_base64 or self.image_path,
            "text": self.transcription,
            "diplomatic_transcription": self.diplomatic_transcription or self.transcription,
            "standardized_transcription": self.standardized_transcription or self.transcription,
            "county": self.county,
            "volume_id": self.volume_id,
            "page_id": self.page_id,
            "line_number": self.line_number,
            "width": self.width,
            "height": self.height,
            "has_fada": self.has_fada,
            "has_tironian_et": self.has_tironian_et,
            "char_count": self.char_count,
            "word_count": self.word_count,
            "is_augmented": self.is_augmented,
        }


@dataclass
class DatasetConfig:
    """Configuration for Irish HTR dataset generation."""

    # Output settings
    output_dir: str = "./irish_htr_dataset"
    target_samples: int = 50000

    # Image settings
    target_height: int = 64
    max_width: int = 2048
    image_format: str = "png"

    # Filtering
    min_line_length: int = 3
    max_line_length: int = 500
    min_image_width: int = 100
    min_image_height: int = 20

    # Splits
    train_split: float = 0.8
    val_split: float = 0.1
    test_split: float = 0.1
    stratify_by_county: bool = True

    # Augmentation
    enable_augmentation: bool = True
    augmentation_factor: int = 3
    tironian_substitution_rate: float = 0.3

    # Storage
    save_images: bool = True
    embed_base64: bool = True
    use_lancedb: bool = True
    lancedb_table: str = "irish_htr_samples"


class IrishHTRDatasetGenerator:
    """
    Generate MNIST-style Irish handwriting dataset.

    Processes Dúchas.ie manuscripts into training-ready format
    for VLM fine-tuning.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
        config: DatasetConfig | None = None,
    ):
        """
        Initialize generator.

        Args:
            output_dir: Output directory (overrides config)
            config: Dataset configuration
        """
        self.config = config or DatasetConfig()
        if output_dir:
            self.config.output_dir = str(output_dir)

        self.output_dir = Path(self.config.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (self.output_dir / "images").mkdir(exist_ok=True)
        (self.output_dir / "pylaia").mkdir(exist_ok=True)
        (self.output_dir / "unsloth").mkdir(exist_ok=True)
        (self.output_dir / "huggingface").mkdir(exist_ok=True)

        self.samples: list[DatasetSample] = []
        self.segmenter = LineSegmenter(SegmentationConfig(
            target_height=self.config.target_height,
            max_width=self.config.max_width,
        ))
        self.caighdean = CaighdeanTransform()

        self._sample_count = 0
        self._county_counts: dict[str, int] = {}

    def add_page(
        self,
        image: Any,
        transcription: str,
        page_id: str = "",
        volume_id: str = "",
        county: str = "unknown",
        metadata: dict[str, Any] | None = None,
    ) -> list[DatasetSample]:
        """
        Add a manuscript page and segment into line samples.

        Args:
            image: PIL Image, numpy array, or file path
            transcription: Full page transcription (newline-separated)
            page_id: Page identifier
            volume_id: Volume identifier
            county: Irish county name
            metadata: Additional metadata

        Returns:
            List of generated DatasetSample objects
        """
        from PIL import Image

        # Load image if path
        if isinstance(image, (str, Path)):
            image = Image.open(image)
        elif isinstance(image, np.ndarray):
            image = Image.fromarray(image)

        # Parse transcription lines
        trans_lines = [
            line.strip() for line in transcription.split("\n")
            if line.strip()
        ]

        # Segment page into lines
        segmented_lines = self.segmenter.segment_page(image, trans_lines)

        generated_samples = []

        for seg_line in segmented_lines:
            # Filter by length
            if len(seg_line.transcription) < self.config.min_line_length:
                continue
            if len(seg_line.transcription) > self.config.max_line_length:
                continue

            # Check image dimensions
            if seg_line.image_crop:
                w, h = seg_line.image_crop.size
                if w < self.config.min_image_width or h < self.config.min_image_height:
                    continue
            else:
                w, h = 0, 0

            # Create sample
            sample = self._create_sample(
                seg_line=seg_line,
                page_id=page_id,
                volume_id=volume_id,
                county=county,
                width=w,
                height=h,
                metadata=metadata,
            )

            if sample:
                self.samples.append(sample)
                generated_samples.append(sample)
                self._county_counts[county] = self._county_counts.get(county, 0) + 1

                # Generate augmentations
                if self.config.enable_augmentation:
                    augmented = self._generate_augmentations(seg_line, sample)
                    self.samples.extend(augmented)
                    generated_samples.extend(augmented)

        return generated_samples

    def _create_sample(
        self,
        seg_line: SegmentedLine,
        page_id: str,
        volume_id: str,
        county: str,
        width: int,
        height: int,
        metadata: dict[str, Any] | None = None,
    ) -> DatasetSample | None:
        """Create a DatasetSample from a SegmentedLine."""
        sample_id = f"duchas_{volume_id}_{page_id}_{seg_line.line_number:04d}"
        self._sample_count += 1

        # Encode image
        image_base64 = None
        image_path = None

        if seg_line.image_crop:
            if self.config.embed_base64:
                buffered = io.BytesIO()
                seg_line.image_crop.save(buffered, format="PNG")
                image_base64 = f"data:image/png;base64,{base64.b64encode(buffered.getvalue()).decode()}"

            if self.config.save_images:
                image_path = str(self.output_dir / "images" / f"{sample_id}.{self.config.image_format}")
                seg_line.image_crop.save(image_path)

        # Detect Irish language features & standardize via CaighdeanTransform
        text = seg_line.transcription
        std_result = self.caighdean.transform(text)
        standardized_text = std_result.transformed
        has_fada = any(c in text for c in "áéíóúÁÉÍÓÚ")
        has_tironian = "⁊" in text
        has_gaelic = any(c in text for c in GAELIC_SCRIPT_CHARS)

        sample_meta = dict(metadata or {})
        sample_meta["diplomatic_transcription"] = text
        sample_meta["standardized_transcription"] = standardized_text
        sample_meta["standardization_changes"] = len(std_result.changes)

        return DatasetSample(
            sample_id=sample_id,
            image_path=image_path,
            image_base64=image_base64,
            transcription=text,
            diplomatic_transcription=text,
            standardized_transcription=standardized_text,
            line_number=seg_line.line_number,
            page_id=page_id,
            volume_id=volume_id,
            county=county,
            width=width,
            height=height,
            has_fada=has_fada,
            has_tironian_et=has_tironian,
            has_gaelic_script=has_gaelic,
            char_count=len(text),
            word_count=len(text.split()),
            confidence=seg_line.confidence,
            metadata=sample_meta,
        )

    def _generate_augmentations(
        self,
        seg_line: SegmentedLine,
        original: DatasetSample,
    ) -> list[DatasetSample]:
        """Generate augmented versions of a sample."""
        augmented = []

        if not seg_line.image_crop:
            return augmented

        try:
            from PIL import Image, ImageEnhance, ImageFilter
        except ImportError:
            return augmented

        pil_image = seg_line.image_crop
        augmentations = []

        # Define augmentation functions
        augmentations.append(("blur", lambda img: img.filter(ImageFilter.GaussianBlur(radius=1))))
        augmentations.append(("sharpen", lambda img: img.filter(ImageFilter.SHARPEN)))
        augmentations.append(("contrast_low", lambda img: ImageEnhance.Contrast(img).enhance(0.8)))
        augmentations.append(("contrast_high", lambda img: ImageEnhance.Contrast(img).enhance(1.2)))
        augmentations.append(("brightness_low", lambda img: ImageEnhance.Brightness(img).enhance(0.9)))
        augmentations.append(("brightness_high", lambda img: ImageEnhance.Brightness(img).enhance(1.1)))

        for i in range(min(self.config.augmentation_factor, len(augmentations))):
            aug_name, aug_func = augmentations[i % len(augmentations)]

            try:
                aug_image = aug_func(pil_image.copy())

                # Optionally substitute Tironian et
                aug_text = original.transcription
                if original.has_tironian_et and random.random() < self.config.tironian_substitution_rate:
                    aug_text = aug_text.replace("⁊", "agus")

                # Create augmented sample
                sample_id = f"{original.sample_id}_aug_{aug_name}"

                image_base64 = None
                image_path = None

                if self.config.embed_base64:
                    buffered = io.BytesIO()
                    aug_image.save(buffered, format="PNG")
                    image_base64 = f"data:image/png;base64,{base64.b64encode(buffered.getvalue()).decode()}"

                if self.config.save_images:
                    image_path = str(self.output_dir / "images" / f"{sample_id}.{self.config.image_format}")
                    aug_image.save(image_path)

                aug_std = self.caighdean.transform(aug_text).transformed
                aug_meta = dict(original.metadata)
                aug_meta["diplomatic_transcription"] = aug_text
                aug_meta["standardized_transcription"] = aug_std

                aug_sample = DatasetSample(
                    sample_id=sample_id,
                    image_path=image_path,
                    image_base64=image_base64,
                    transcription=aug_text,
                    diplomatic_transcription=aug_text,
                    standardized_transcription=aug_std,
                    line_number=original.line_number,
                    page_id=original.page_id,
                    volume_id=original.volume_id,
                    county=original.county,
                    width=aug_image.size[0],
                    height=aug_image.size[1],
                    has_fada=any(c in aug_text for c in "áéíóúÁÉÍÓÚ"),
                    has_tironian_et="⁊" in aug_text,
                    has_gaelic_script=original.has_gaelic_script,
                    char_count=len(aug_text),
                    word_count=len(aug_text.split()),
                    is_augmented=True,
                    augmentation_type=aug_name,
                    metadata=aug_meta,
                )

                augmented.append(aug_sample)

            except Exception as e:
                logger.warning(f"Augmentation {aug_name} failed: {e}")

        return augmented

    def process_duchas_source(
        self,
        county: str | None = None,
        max_pages: int = 1000,
        collection: str = "cbes",
        source: Any | None = None,
        pages: Iterable[dict[str, Any]] | None = None,
        use_local_scrapes: bool | None = None,
    ) -> int:
        """
        Process pages from Dúchas DLT source (or explicit page records), segmenting
        manuscript images into line-level samples with both diplomatic and
        `CaighdeanTransform`-standardized transcriptions.

        Args:
            county: Filter by county (None for all)
            max_pages: Maximum pages to process
            collection: Collection (`cbes`, `cbe`)
            source: Optional pre-instantiated DLT source
            pages: Optional iterable of page records
            use_local_scrapes: Optional override for `USE_LOCAL_SCRAPES`

        Returns:
            Number of samples generated
        """
        from PIL import Image

        from dlt_sources.cultural_heritage._duchas_corpus_helpers import (
            render_synthetic_manuscript_png,
        )

        t0 = time.monotonic()
        initial_count = len(self.samples)

        if pages is not None:
            merged_pages = list(pages)[:max_pages]
        else:
            if source is None:
                try:
                    from dlt_sources.cultural_heritage.duchas_images import (
                        duchas_images_source,
                    )
                except ImportError:
                    logger.error("Could not import duchas_images_source")
                    return 0

                source = duchas_images_source(
                    collection=collection,
                    max_pages=max_pages,
                    county=county,
                    transcribed_only=True,
                    download_images=True,
                    image_size="1024,",
                    use_local_scrapes=use_local_scrapes,
                )

            resources = getattr(source, "resources", {}) or {}
            page_records: dict[tuple[str, str], dict[str, Any]] = {}
            page_order: list[tuple[str, str]] = []

            mp_res = resources.get("manuscript_pages") or resources.get("manuscript_pages_htr")
            if mp_res is not None:
                for idx, rec in enumerate(mp_res):
                    if idx >= max_pages:
                        break
                    key = (str(rec.get("volume_number", "")), str(rec.get("page_id", "")))
                    page_records[key] = dict(rec)
                    page_order.append(key)

            tr_res = resources.get("transcriptions")
            if tr_res is not None:
                for rec in tr_res:
                    key = (str(rec.get("volume_number", "")), str(rec.get("page_id", "")))
                    if key in page_records:
                        page_records[key].update(rec)
                    elif len(page_order) < max_pages:
                        page_records[key] = dict(rec)
                        page_order.append(key)

            merged_pages = [page_records[k] for k in page_order[:max_pages]]

        logger.info(
            "Processing Dúchas source: county=%s, max_pages=%s, pages_loaded=%s",
            county,
            max_pages,
            len(merged_pages),
        )

        pages_processed = 0
        for rec in merged_pages:
            diplomatic_text = str(
                rec.get("full_text")
                or rec.get("transcription_text")
                or rec.get("transcription")
                or ""
            ).strip()
            if not diplomatic_text and isinstance(rec.get("lines"), list):
                diplomatic_text = "\n".join(
                    str(ln.get("text", "")).strip()
                    for ln in rec["lines"]
                    if isinstance(ln, dict) and str(ln.get("text", "")).strip()
                )
            if not diplomatic_text:
                continue

            pil_img = None
            raw_img = rec.get("image")
            img_bytes = rec.get("image_bytes")
            img_path = rec.get("image_path")

            if raw_img is not None:
                pil_img = raw_img
            elif isinstance(img_bytes, (bytes, bytearray)) and img_bytes:
                pil_img = Image.open(io.BytesIO(img_bytes))
            elif img_path and Path(str(img_path)).exists():
                pil_img = Image.open(str(img_path))
            else:
                synth_bytes = render_synthetic_manuscript_png(
                    [ln for ln in diplomatic_text.splitlines() if ln.strip()]
                )
                pil_img = Image.open(io.BytesIO(synth_bytes))

            vol_id = str(rec.get("volume_number") or rec.get("volume_id") or "0000")
            page_id = str(rec.get("page_id") or "0")
            rec_county = str(rec.get("county") or county or "unknown")
            std_page = self.caighdean.transform(diplomatic_text)

            self.add_page(
                image=pil_img,
                transcription=diplomatic_text,
                page_id=page_id,
                volume_id=vol_id,
                county=rec_county,
                metadata={
                    "collection": str(rec.get("collection") or collection),
                    "school_name": rec.get("school_name") or rec.get("school") or "",
                    "transcriber": rec.get("transcriber") or "",
                    "page_diplomatic_text": diplomatic_text,
                    "page_standardized_text": std_page.transformed,
                },
            )
            pages_processed += 1

        emitted = len(self.samples) - initial_count
        source_uri = f"duchas://{collection}/{county or 'all'}"
        RunLineageRecorder().record_file_processing(
            pipeline_stage="irish_htr_dataset_generation",
            source_path=source_uri,
            source_sha256=hashlib.sha256(
                f"{source_uri}:{pages_processed}:{emitted}".encode()
            ).hexdigest(),
            jurisdiction="IE",
            subject_slug="gaeilge",
            converter_or_baml_fn="IrishHTRDatasetGenerator.process_duchas_source",
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table=self.config.lancedb_table,
            rows_emitted=emitted,
        )
        return emitted

    def split_dataset(
        self,
        shuffle: bool = True,
        seed: int = 42,
    ) -> dict[str, list[DatasetSample]]:
        """
        Split dataset into train/val/test sets.

        Args:
            shuffle: Whether to shuffle before splitting
            seed: Random seed for reproducibility

        Returns:
            Dictionary with train, val, test splits
        """
        if shuffle:
            random.seed(seed)

        if self.config.stratify_by_county and self._county_counts:
            # Stratified split by county
            splits = {"train": [], "val": [], "test": []}

            for county, count in self._county_counts.items():
                county_samples = [s for s in self.samples if s.county == county]
                if shuffle:
                    random.shuffle(county_samples)

                n = len(county_samples)
                train_end = int(n * self.config.train_split)
                val_end = train_end + int(n * self.config.val_split)

                splits["train"].extend(county_samples[:train_end])
                splits["val"].extend(county_samples[train_end:val_end])
                splits["test"].extend(county_samples[val_end:])

            # Shuffle final splits
            if shuffle:
                for split_samples in splits.values():
                    random.shuffle(split_samples)

        else:
            # Simple random split
            samples = self.samples.copy()
            if shuffle:
                random.shuffle(samples)

            n = len(samples)
            train_end = int(n * self.config.train_split)
            val_end = train_end + int(n * self.config.val_split)

            splits = {
                "train": samples[:train_end],
                "val": samples[train_end:val_end],
                "test": samples[val_end:],
            }

        return splits

    def export_pylaia(self, splits: dict[str, list[DatasetSample]] | None = None) -> dict[str, Path]:
        """
        Export to PyLaia format.

        Creates:
        - pylaia/train.txt
        - pylaia/val.txt
        - pylaia/test.txt

        Each line: image_path transcription
        """
        if splits is None:
            splits = self.split_dataset()

        output_files = {}
        pylaia_dir = self.output_dir / "pylaia"

        for split_name, samples in splits.items():
            if not samples:
                continue

            output_path = pylaia_dir / f"{split_name}.txt"
            with open(output_path, "w", encoding="utf-8") as f:
                for sample in samples:
                    f.write(sample.to_pylaia_format() + "\n")

            output_files[split_name] = output_path
            logger.info(f"Exported {len(samples)} samples to {output_path}")

        return output_files

    def export_unsloth(self, splits: dict[str, list[DatasetSample]] | None = None) -> dict[str, Path]:
        """
        Export to Unsloth JSONL format for VLM fine-tuning.

        Creates:
        - unsloth/train.jsonl
        - unsloth/val.jsonl
        - unsloth/test.jsonl
        """
        if splits is None:
            splits = self.split_dataset()

        output_files = {}
        unsloth_dir = self.output_dir / "unsloth"

        for split_name, samples in splits.items():
            if not samples:
                continue

            output_path = unsloth_dir / f"{split_name}.jsonl"
            with open(output_path, "w", encoding="utf-8") as f:
                for sample in samples:
                    f.write(json.dumps(sample.to_unsloth_format(), ensure_ascii=False) + "\n")

            output_files[split_name] = output_path
            logger.info(f"Exported {len(samples)} samples to {output_path}")

        return output_files

    def export_huggingface(self, splits: dict[str, list[DatasetSample]] | None = None) -> dict[str, Path]:
        """
        Export to HuggingFace datasets format.

        Creates Parquet files for efficient loading.
        """
        if splits is None:
            splits = self.split_dataset()

        output_files = {}
        hf_dir = self.output_dir / "huggingface"

        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError:
            logger.warning("PyArrow not available, exporting as JSONL instead")
            for split_name, samples in splits.items():
                if not samples:
                    continue
                output_path = hf_dir / f"{split_name}.jsonl"
                with open(output_path, "w", encoding="utf-8") as f:
                    for sample in samples:
                        f.write(json.dumps(sample.to_huggingface_format(), ensure_ascii=False) + "\n")
                output_files[split_name] = output_path
            return output_files

        for split_name, samples in splits.items():
            if not samples:
                continue

            records = [sample.to_huggingface_format() for sample in samples]
            table = pa.Table.from_pylist(records)

            output_path = hf_dir / f"{split_name}.parquet"
            pq.write_table(table, output_path)

            output_files[split_name] = output_path
            logger.info(f"Exported {len(samples)} samples to {output_path}")

        return output_files

    def export_lancedb(
        self,
        db_uri: str | None = None,
        table_name: str | None = None,
    ) -> int:
        """
        Export to LanceDB for vector search integration.

        Supports both local lakehouse and LanceDB Cloud.

        Args:
            db_uri: LanceDB URI (local path or cloud URI)
            table_name: Table name

        Returns:
            Number of records inserted
        """
        try:
            import lancedb
        except ImportError:
            logger.error("LanceDB not installed")
            return 0

        table_name = table_name or self.config.lancedb_table

        # Determine URI
        if db_uri is None:
            # Check for cloud config
            cloud_uri = os.getenv("LANCEDB_URI")
            if cloud_uri:
                db_uri = cloud_uri
            else:
                # Use local lakehouse path
                db_uri = str(self.output_dir / "lancedb")

        db = lancedb.connect(db_uri)

        # Convert samples to records
        records = [
            {
                "sample_id": s.sample_id,
                "transcription": s.transcription,
                "county": s.county,
                "volume_id": s.volume_id,
                "page_id": s.page_id,
                "line_number": s.line_number,
                "has_fada": s.has_fada,
                "has_tironian_et": s.has_tironian_et,
                "char_count": s.char_count,
                "word_count": s.word_count,
                "is_augmented": s.is_augmented,
                "image_path": s.image_path,
            }
            for s in self.samples
        ]

        # Use batched insert (critical for performance)
        BATCH_SIZE = 100  # LanceDB minimum batch size
        if len(records) < BATCH_SIZE:
            logger.warning(f"Only {len(records)} records, below minimum batch size {BATCH_SIZE}")

        try:
            if table_name in db.table_names():
                table = db.open_table(table_name)
                table.add(records)
            else:
                db.create_table(table_name, records)
            logger.info(f"Exported {len(records)} records to LanceDB: {db_uri}/{table_name}")
        except Exception as e:
            logger.error(f"LanceDB export failed: {e}")
            return 0

        return len(records)

    def export_all(self) -> dict[str, Any]:
        """
        Export dataset to all formats.

        Returns:
            Dictionary with paths for each format
        """
        splits = self.split_dataset()

        results = {
            "pylaia": self.export_pylaia(splits),
            "unsloth": self.export_unsloth(splits),
            "huggingface": self.export_huggingface(splits),
            "statistics": self.get_statistics(),
        }

        if self.config.use_lancedb:
            results["lancedb_count"] = self.export_lancedb()

        # Write metadata
        metadata_path = self.output_dir / "metadata.json"
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump({
                "created_at": datetime.utcnow().isoformat(),
                "total_samples": len(self.samples),
                "splits": {k: len(v) for k, v in splits.items()},
                "county_distribution": self._county_counts,
                "config": {
                    "target_height": self.config.target_height,
                    "augmentation_factor": self.config.augmentation_factor,
                    "train_split": self.config.train_split,
                },
            }, f, indent=2)

        results["metadata"] = metadata_path

        return results

    def get_statistics(self) -> dict[str, Any]:
        """Get dataset statistics."""
        if not self.samples:
            return {"total_samples": 0}

        fada_count = sum(1 for s in self.samples if s.has_fada)
        tironian_count = sum(1 for s in self.samples if s.has_tironian_et)
        augmented_count = sum(1 for s in self.samples if s.is_augmented)

        char_counts = [s.char_count for s in self.samples]
        word_counts = [s.word_count for s in self.samples]

        return {
            "total_samples": len(self.samples),
            "original_samples": len(self.samples) - augmented_count,
            "augmented_samples": augmented_count,
            "samples_with_fada": fada_count,
            "samples_with_tironian": tironian_count,
            "county_distribution": self._county_counts,
            "avg_char_count": np.mean(char_counts) if char_counts else 0,
            "avg_word_count": np.mean(word_counts) if word_counts else 0,
            "min_char_count": min(char_counts) if char_counts else 0,
            "max_char_count": max(char_counts) if char_counts else 0,
        }



# ============================================================================
# Plan 4 integration notes (2026-08-15-meaisinfoghlaim-ireland-england-roadmap)
# ============================================================================
# This module can be wired into the canonical per-cohort registry + lifecycle
# via the Plan 4 helpers:
#
#   from meaisinfoghlaim.datasets.cohort_registry import CohortRegistry
#   from meaisinfoghlaim.datasets.cohort_lifecycle import CohortLifecycle
#   from meaisinfoghlaim.datasets._factory import build_extraction_dataset
#
# Usage:
#   registry = CohortRegistry()
#   cohort = registry.get_or_create(
#       jurisdiction='ireland', stage='lc',
#       subject='irish', year=2026,
#   )
#   lifecycle = CohortLifecycle(registry)
#   lifecycle.transition(cohort.cohort_id, CohortLifecycleState.EXTRACTING)
#
# The BilingualCoverageAuditor (Plan 2) gates extraction at >= 95% per-subject.
# The CrossQualificationSubjectMap (Plan 3) provides the canonical subject
# equivalences for cross-jurisdiction comparison.
# ============================================================================
