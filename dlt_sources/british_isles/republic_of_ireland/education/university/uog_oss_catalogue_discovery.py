"""University of Galway School & Module Catalogue Discovery (100% OSS Browser).

Discovers University of Galway schools and module descriptors using
``cianfhoghlaim.oss_browser.OssBrowserRouter`` (Crawl4AI -> Playwright CDP ->
cache-first ``httpx``). Includes a deterministic offline fixture fallback that
joins canonical module codes (``CS4423``, ``MP491``, ``GA100``, ``GA201``,
``GA81010``) read-only to ``leabharlann/ollscoil_na_gaillimhe``.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import dlt
import structlog
from pydantic import BaseModel, Field

from cianfhoghlaim.oss_browser import OssBrowserRouter

logger = structlog.get_logger(__name__)

UOG_ALLOWED_DOMAINS: set[str] = {"universityofgalway.ie", "nuigalway.ie"}

UOG_SEED_URLS: tuple[str, ...] = (
    "https://www.universityofgalway.ie/colleges-and-schools/",
    "https://www.universityofgalway.ie/course-information/module/",
)

DEFAULT_UOG_ARCHIVE_ROOT = Path(
    os.environ.get(
        "UNIVERSITY_PERSONAL_ARCHIVE_PATH",
        "/Users/cianmacandeisigh/dev/leabharlann/ollscoil_na_gaillimhe",
    )
)

# Regex matching UoG module codes such as CS4423, MP491, GA100, GA201, GA81010.
MODULE_CODE_RE = re.compile(r"\b([A-Z]{2,3}\d{3,5})\b")

# Canonical mapping from UoG module code to expected local archive directory
# tokens inside ``leabharlann/ollscoil_na_gaillimhe`` (read-only join).
MODULE_ARCHIVE_ALIASES: dict[str, tuple[str, ...]] = {
    "CS4423": ("cs4423", "mata/networks", "networks"),
    "MP491": ("mp491", "mata/non_linear_systems", "non_linear_systems"),
    "GA100": ("ga100", "g100_cruinneas_na_gaeilge", "irish/g100_cruinneas_na_gaeilge"),
    "GA201": ("ga201", "ga201_ceart_na_gaeilge_2", "irish/ga201_ceart_na_gaeilge_2"),
    "GA81010": (
        "ga81010",
        "ga81010_éisteach_agus_labhairt_c1",
        "irish/ga81010_éisteach_agus_labhairt_c1",
    ),
}


class UogSchoolRecord(BaseModel):
    """Discovered University of Galway college/school record."""

    school_id: str
    name: str
    college: str
    url: str
    discovery_backend: str = "offline_fixture"


class UogModuleRecord(BaseModel):
    """Discovered University of Galway module joined to local leabharlann archive."""

    module_code: str
    title: str
    school_id: str
    ects: int = 5
    url: str
    discovery_backend: str = "offline_fixture"
    archive_matched: bool = False
    archive_rel_paths: list[str] = Field(default_factory=list)
    archive_file_count: int = 0


class UogDiscoveryBundle(BaseModel):
    """Combined school + module discovery output."""

    schools: list[UogSchoolRecord]
    modules: list[UogModuleRecord]
    used_offline_fallback: bool = False


UOG_OFFLINE_SCHOOL_FIXTURES: tuple[UogSchoolRecord, ...] = (
    UogSchoolRecord(
        school_id="school-of-computer-science",
        name="School of Computer Science",
        college="College of Science and Engineering",
        url="https://www.universityofgalway.ie/science-engineering/school-of-computer-science/",
    ),
    UogSchoolRecord(
        school_id="school-of-mathematical-and-statistical-sciences",
        name="School of Mathematical and Statistical Sciences",
        college="College of Science and Engineering",
        url="https://www.universityofgalway.ie/science-engineering/school-of-maths/",
    ),
    UogSchoolRecord(
        school_id="scoil-na-gaeilge",
        name="Scoil na Gaeilge / Discipline of Irish",
        college="College of Arts, Social Sciences, and Celtic Studies",
        url="https://www.universityofgalway.ie/colleges-and-schools/arts-social-sciences-and-celtic-studies/languages-literatures-cultures/disciplines/irish/",
    ),
    UogSchoolRecord(
        school_id="school-of-education",
        name="School of Education",
        college="College of Arts, Social Sciences, and Celtic Studies",
        url="https://www.universityofgalway.ie/colleges-and-schools/arts-social-sciences-and-celtic-studies/education/",
    ),
)

UOG_OFFLINE_MODULE_FIXTURES: tuple[UogModuleRecord, ...] = (
    UogModuleRecord(
        module_code="CS4423",
        title="Networks",
        school_id="school-of-computer-science",
        ects=5,
        url="https://www.universityofgalway.ie/course-information/module/CS4423",
    ),
    UogModuleRecord(
        module_code="MP491",
        title="Nonlinear Systems",
        school_id="school-of-mathematical-and-statistical-sciences",
        ects=5,
        url="https://www.universityofgalway.ie/course-information/module/MP491",
    ),
    UogModuleRecord(
        module_code="GA100",
        title="Cruinneas na Gaeilge",
        school_id="scoil-na-gaeilge",
        ects=5,
        url="https://www.universityofgalway.ie/course-information/module/GA100",
    ),
    UogModuleRecord(
        module_code="GA201",
        title="Ceart na Gaeilge 2",
        school_id="scoil-na-gaeilge",
        ects=5,
        url="https://www.universityofgalway.ie/course-information/module/GA201",
    ),
    UogModuleRecord(
        module_code="GA81010",
        title="Éisteacht agus Labhairt C1",
        school_id="scoil-na-gaeilge",
        ects=10,
        url="https://www.universityofgalway.ie/course-information/module/GA81010",
    ),
)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "uog-school"


def _infer_school_for_code(code: str) -> str:
    upper = code.upper()
    if upper.startswith(("CS", "CT")):
        return "school-of-computer-science"
    if upper.startswith(("MP", "MA", "ST")):
        return "school-of-mathematical-and-statistical-sciences"
    if upper.startswith(("GA", "GF", "G1")):
        return "scoil-na-gaeilge"
    if upper.startswith(("ED", "BM")):
        return "school-of-education"
    return "university-of-galway-general"


def parse_schools_from_markdown(
    markdown: str,
    links: Sequence[str],
    *,
    backend: str,
) -> list[UogSchoolRecord]:
    """Extract UoG school entries from scraped Markdown and link lists."""
    schools: dict[str, UogSchoolRecord] = {}
    for line in markdown.splitlines():
        cleaned = line.lstrip("#- ").strip()
        if not cleaned:
            continue
        if re.search(r"\b(School of|Scoil na)\b", cleaned, re.IGNORECASE):
            sid = _slugify(cleaned)
            matched_url = next(
                (ln for ln in links if sid.replace("-", "") in ln.lower().replace("-", "")),
                "https://www.universityofgalway.ie/colleges-and-schools/",
            )
            schools[sid] = UogSchoolRecord(
                school_id=sid,
                name=cleaned,
                college="University of Galway",
                url=matched_url,
                discovery_backend=backend,
            )
    return list(schools.values())


def parse_modules_from_markdown(
    markdown: str,
    *,
    base_url: str,
    backend: str,
) -> list[UogModuleRecord]:
    """Extract UoG module codes and titles from scraped Markdown lines."""
    modules: dict[str, UogModuleRecord] = {}
    for line in markdown.splitlines():
        cleaned = line.lstrip("#- ").strip()
        if not cleaned:
            continue
        match = MODULE_CODE_RE.search(cleaned)
        if not match:
            continue
        code = match.group(1).upper()
        remainder = cleaned[match.end() :].lstrip(" :\u2014\u2013-").strip()
        title = remainder or code
        modules[code] = UogModuleRecord(
            module_code=code,
            title=title,
            school_id=_infer_school_for_code(code),
            ects=10 if code == "GA81010" else 5,
            url=f"{base_url.rstrip('/')}/{code}",
            discovery_backend=backend,
        )
    return list(modules.values())


def join_modules_to_leabharlann(
    modules: Sequence[UogModuleRecord],
    archive_root: Path | None = None,
) -> list[UogModuleRecord]:
    """Join discovered UoG modules read-only against ``leabharlann/ollscoil_na_gaillimhe``."""
    root = archive_root if archive_root is not None else DEFAULT_UOG_ARCHIVE_ROOT
    indexed_entries: list[tuple[str, Path]] = []
    if root.is_dir():
        for entry in sorted(root.rglob("*")):
            if entry.name.startswith("."):
                continue
            rel = entry.relative_to(root).as_posix()
            indexed_entries.append((rel, entry))

    joined: list[UogModuleRecord] = []
    for mod in modules:
        aliases = MODULE_ARCHIVE_ALIASES.get(
            mod.module_code.upper(), (mod.module_code.lower(),)
        )
        matched_dirs: list[str] = []
        file_count = 0
        for rel, entry in indexed_entries:
            rel_lower = rel.lower()
            if any(
                rel_lower == alias
                or rel_lower.startswith(f"{alias}/")
                or f"/{alias}/" in f"/{rel_lower}/"
                or entry.name.lower().startswith(alias)
                for alias in aliases
            ):
                if entry.is_dir():
                    matched_dirs.append(rel)
                elif entry.is_file():
                    file_count += 1
                    parent_rel = entry.parent.relative_to(root).as_posix()
                    if parent_rel != "." and parent_rel not in matched_dirs:
                        matched_dirs.append(parent_rel)

        joined.append(
            mod.model_copy(
                update={
                    "archive_matched": bool(matched_dirs or file_count > 0),
                    "archive_rel_paths": sorted(set(matched_dirs)),
                    "archive_file_count": file_count,
                }
            )
        )
    return joined


def discover_uog_catalogue(
    router: OssBrowserRouter | None = None,
    *,
    seed_urls: Sequence[str] | None = None,
    archive_root: Path | None = None,
    use_offline_fallback: bool = True,
) -> UogDiscoveryBundle:
    """Discover UoG schools & modules via ``OssBrowserRouter`` with offline fallback."""
    active_router = router or OssBrowserRouter(allow_domains=UOG_ALLOWED_DOMAINS)
    urls = tuple(seed_urls) if seed_urls is not None else UOG_SEED_URLS

    schools_by_id: dict[str, UogSchoolRecord] = {}
    modules_by_code: dict[str, UogModuleRecord] = {}
    scrape_succeeded = False

    for url in urls:
        try:
            res = active_router.scrape(url)
            scrape_succeeded = True
            for school in parse_schools_from_markdown(
                res.markdown, res.links, backend=res.backend
            ):
                schools_by_id[school.school_id] = school
            for module in parse_modules_from_markdown(
                res.markdown,
                base_url="https://www.universityofgalway.ie/course-information/module",
                backend=res.backend,
            ):
                modules_by_code[module.module_code] = module
        except Exception as exc:
            logger.warning("uog_oss_catalogue.scrape_failed", url=url, error=str(exc))

    used_offline_fallback = False
    if use_offline_fallback and (not scrape_succeeded or not modules_by_code):
        used_offline_fallback = True
        for school in UOG_OFFLINE_SCHOOL_FIXTURES:
            schools_by_id.setdefault(school.school_id, school)
        for module in UOG_OFFLINE_MODULE_FIXTURES:
            modules_by_code.setdefault(module.module_code, module)

    joined_modules = join_modules_to_leabharlann(
        list(modules_by_code.values()), archive_root=archive_root
    )
    return UogDiscoveryBundle(
        schools=list(schools_by_id.values()),
        modules=joined_modules,
        used_offline_fallback=used_offline_fallback,
    )


@dlt.source(name="uog_oss_catalogue")
def uog_oss_catalogue_source(
    router: OssBrowserRouter | None = None,
    archive_root: Path | None = None,
    use_offline_fallback: bool = True,
) -> list[Any]:
    """DLT source yielding University of Galway schools and archive-joined modules."""
    bundle = discover_uog_catalogue(
        router=router,
        archive_root=archive_root,
        use_offline_fallback=use_offline_fallback,
    )

    @dlt.resource(
        name="uog_schools",
        write_disposition="merge",
        primary_key="school_id",
    )
    def uog_schools() -> Iterator[dict[str, Any]]:
        for school in bundle.schools:
            yield school.model_dump()

    @dlt.resource(
        name="uog_modules",
        write_disposition="merge",
        primary_key="module_code",
    )
    def uog_modules() -> Iterator[dict[str, Any]]:
        for module in bundle.modules:
            yield module.model_dump()

    return [uog_schools, uog_modules]


__all__ = [
    "DEFAULT_UOG_ARCHIVE_ROOT",
    "MODULE_ARCHIVE_ALIASES",
    "UOG_ALLOWED_DOMAINS",
    "UOG_OFFLINE_MODULE_FIXTURES",
    "UOG_OFFLINE_SCHOOL_FIXTURES",
    "UOG_SEED_URLS",
    "UogDiscoveryBundle",
    "UogModuleRecord",
    "UogSchoolRecord",
    "discover_uog_catalogue",
    "join_modules_to_leabharlann",
    "parse_modules_from_markdown",
    "parse_schools_from_markdown",
    "uog_oss_catalogue_source",
]
