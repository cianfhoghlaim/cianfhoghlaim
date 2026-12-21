"""Layer 4 Asset Generation — University of Galway thesis figures from DuckLake."""
import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from dagster import (
    AssetExecutionContext,
    AssetKey,
    MaterializeResult,
    MetadataValue,
    asset,
)

from cianfhoghlaim.dlt_common import lakehouse_connection

FIGURES_DIR = Path(
    os.environ.get(
        "UOG_THESIS_FIGURES_DIR",
        str(Path(__file__).resolve().parents[4] / "stedding" / "artifacts" / "figures" / "thesis"),
    )
)


def _query_ducklake_table(table_name: str) -> list[dict[str, Any]]:
    try:
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
            rows = con.execute(f"SELECT * FROM lake.cianfhoghlaim.{table_name}").fetchall()
            cols = [d[0] for d in con.description]
            return [dict(zip(cols, r, strict=False)) for r in rows]
    except Exception:
        return []


def _save(fig: Any, name: str) -> str:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / name
    try:
        fig.savefig(str(path), format="pdf", bbox_inches="tight")
    except Exception:
        png_path = path.with_suffix(".png")
        fig.savefig(str(png_path), format="png", bbox_inches="tight")
        return str(png_path)
    return str(path)


def _make_cs4423_module_dossier(
    artefacts: Iterable[dict[str, Any]], topics: Iterable[dict[str, Any]]
) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    artefact_list = [a for a in artefacts if a.get("module_code") == "CS4423"]
    topic_list = [t for t in topics if t.get("module_code") == "CS4423"]
    if not artefact_list and not topic_list:
        return None
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.set_title("CS4423 — Numerical Analysis 2 module dossier")
    ax.set_xlabel("Artefact index")
    ax.set_ylabel("Artefact kind")
    kinds = [str(a.get("artefact_kind", "OTHER")) for a in artefact_list]
    if kinds:
        ax.bar(range(len(kinds)), [1] * len(kinds), tick_label=kinds)
    if topic_list:
        topic_names = [str(t.get("topic_name", ""))[:30] for t in topic_list[:10]]
        ax.text(
            0.05,
            0.95,
            "Topics:\n" + "\n".join(topic_names),
            transform=ax.transAxes,
            verticalalignment="top",
            fontsize=8,
        )
    return _save(fig, "cs4423_module_dossier.pdf")


def _make_mp491_handwritten_ocr_sample() -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.set_title("MP491 — handwritten HTR sample")
    ax.text(
        0.5,
        0.5,
        "Handwritten HTR sample rendered once MP491 PDFs\nare ingested via the personal-archive DLT pipeline.",
        ha="center",
        va="center",
        transform=ax.transAxes,
        fontsize=12,
    )
    ax.set_axis_off()
    return _save(fig, "mp491_handwritten_ocr_sample.pdf")


def _make_numerical_analysis_2_topic_graph(topics: Iterable[dict[str, Any]]) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    topic_list = [t for t in topics if t.get("module_code") == "CS4423"]
    if not topic_list:
        return None
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.set_title("CS4423 — Topic graph (Numerical Analysis 2)")
    counts: dict[str, int] = {}
    for t in topic_list:
        c = str(t.get("topic_category", "OTHER"))
        counts[c] = counts.get(c, 0) + 1
    ax.bar(list(counts.keys()), list(counts.values()), color="seagreen")
    ax.set_xlabel("Topic category")
    ax.set_ylabel("Topic count")
    ax.tick_params(axis="x", rotation=30)
    return _save(fig, "numerical_analysis_2_topic_graph.pdf")


def _make_transcript_join_coverage(
    artefacts: Iterable[dict[str, Any]], transcripts: Iterable[dict[str, Any]]
) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    artefact_list = list(artefacts)
    transcript_list = list(transcripts)
    if not artefact_list:
        return None
    n_total = len(artefact_list)
    transcript_keys = {
        (str(t.get("module_code", "")), int(t.get("academic_year", 0) or 0))
        for t in transcript_list
    }
    n_joined = sum(
        1
        for a in artefact_list
        if (str(a.get("module_code", "")), int(a.get("academic_year", 0) or 0)) in transcript_keys
    )
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.set_title("Transcript join coverage")
    ax.bar(["Joined", "Not joined"], [n_joined, n_total - n_joined], color=["steelblue", "lightgray"])
    ax.set_ylabel("Artefact count")
    pct = 100.0 * n_joined / n_total if n_total else 0.0
    ax.text(0.5, 0.95, f"{pct:.1f}% coverage", ha="center", va="top", transform=ax.transAxes, fontsize=14)
    return _save(fig, "transcript_join_coverage.pdf")


def _make_cross_module_topic_heatmap(topics: Iterable[dict[str, Any]]) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    topic_list = list(topics)
    if not topic_list:
        return None
    modules = sorted({str(t.get("module_code", "")) for t in topic_list if t.get("module_code")})
    categories = sorted({str(t.get("topic_category", "")) for t in topic_list if t.get("topic_category")})
    if not modules or not categories:
        return None
    matrix = [[0] * len(categories) for _ in modules]
    module_index = {m: i for i, m in enumerate(modules)}
    cat_index = {c: i for i, c in enumerate(categories)}
    for t in topic_list:
        m = str(t.get("module_code", ""))
        c = str(t.get("topic_category", ""))
        if m in module_index and c in cat_index:
            matrix[module_index[m]][cat_index[c]] += 1
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.imshow(matrix, cmap="Greens", aspect="auto")
    ax.set_xticks(range(len(categories)))
    ax.set_xticklabels(categories, rotation=45, ha="right")
    ax.set_yticks(range(len(modules)))
    ax.set_yticklabels(modules)
    ax.set_title("Cross-module topic heatmap")
    return _save(fig, "cross_module_topic_heatmap.pdf")


def _make_personal_archive_programme_distribution(artefacts: Iterable[dict[str, Any]]) -> str | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    programmes: dict[str, int] = {}
    for a in artefacts:
        p = str(a.get("programme", "OTHER") or "OTHER")
        programmes[p] = programmes.get(p, 0) + 1
    if not programmes:
        return None
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.pie(list(programmes.values()), labels=list(programmes.keys()), autopct="%1.1f%%", startangle=90)
    ax.set_title("Personal archive programme distribution")
    ax.axis("equal")
    return _save(fig, "personal_archive_programme_distribution.pdf")


@asset(
    key=["uog_personal_archive", "thesis_figures"],
    group_name="4_asset_generation_education_ie_uog_personal_archive",
    compute_kind="python",
    description="Generates 6 thesis figures from DuckLake `lake.cianfhoghlaim` personal archive tables.",
    deps=[AssetKey(["uog_personal_archive", "embed_lance"])],
)
def uog_personal_archive_thesis_figures(context: AssetExecutionContext) -> MaterializeResult:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    artefacts = _query_ducklake_table("personal_archive_artefacts")
    topics = _query_ducklake_table("personal_archive_topics")
    transcripts = _query_ducklake_table("student_transcripts")

    raw_figures: list[str | None] = [
        _make_cs4423_module_dossier(artefacts, topics),
        _make_mp491_handwritten_ocr_sample(),
        _make_numerical_analysis_2_topic_graph(topics),
        _make_transcript_join_coverage(artefacts, transcripts),
        _make_cross_module_topic_heatmap(topics),
        _make_personal_archive_programme_distribution(artefacts),
    ]
    figures = [f for f in raw_figures if f is not None]
    return MaterializeResult(
        metadata={
            "figures": MetadataValue.json(figures),
            "figures_dir": str(FIGURES_DIR),
            "n_artefacts": len(artefacts),
            "n_topics": len(topics),
            "n_transcripts": len(transcripts),
        }
    )


__all__ = [
    "FIGURES_DIR",
    "uog_personal_archive_thesis_figures",
]
