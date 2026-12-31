"""Canonical 8-Subnation British Isles Primary & Secondary Curriculum Registry Loader (BIEP v3).

Covers all 8 British Isles subnations with ZERO placeholder `example.gov` URLs:
- Tier-1 Priority (Primary + Lower Secondary + Upper Secondary):
  1. Republic of Ireland (`republic_of_ireland` / `ie`): English (`en`) & Irish (`ga`) — Aistear, Primary Framework Stages 1-4, Junior Cycle, Senior Cycle / Leaving Certificate.
  2. England (`england` / `eng`): English (`en`) — EYFS, Primary National Curriculum KS1-KS2, Secondary KS3, UK NCCE Computing, GCSE & GCE A-Level across AQA, OCR, and Pearson Edexcel.
  3. Northern Ireland (`northern_ireland` / `ni`): English (`en`), Irish (`ga`), & Ulster-Scots (`uls`) — CCEA Foundation, KS1-KS2 Primary, KS3, CCEA GCSE & GCE AS/A-Level, Gaeloideachas, Ulster-Scots Agency.
  4. Scotland (`scotland` / `sct`): English (`en`), Scottish Gaelic (`gd`), & Scots (`sco`) — Education Scotland CfE Early-Fourth Level (Primary P1-P7 & S1-S3), GME, Scots Language, SQA National 3/4/5, Higher & Advanced Higher.
- Tier-2 Foundation:
  5. Wales (`wales` / `wls`): Curriculum for Wales Progression Steps 1-5 & WJEC (`en`, `cy`)
  6. Isle of Man (`isle_of_man` / `im`): IoM DESC Curriculum (`en`, `gv`)
  7. Jersey (`jersey` / `je`): Jersey Curriculum (`en`, `nrf`)
  8. Guernsey (`guernsey` / `gg`): Bailiwick of Guernsey Curriculum (`en`, `nrf`)
"""
from __future__ import annotations

import logging

from .registry_api import SubjectRegistryRow, _ibis_conn, insert_subject

logger = logging.getLogger(__name__)

SUBNATION_SLUGS: dict[str, str] = {
    "republic_of_ireland": "ie",
    "ireland": "ie",
    "england": "eng",
    "northern_ireland": "ni",
    "scotland": "sct",
    "wales": "wls",
    "isle_of_man": "im",
    "jersey": "je",
    "guernsey": "gg",
}


def load_republic_of_ireland_subjects() -> list[SubjectRegistryRow]:
    """Republic of Ireland (NCCA & SEC): Primary (EN+GA), Junior Cycle (EN+GA), and Leaving Certificate (EN+GA)."""
    rows: list[SubjectRegistryRow] = []

    # 1. Early Years (Aistear) & Redeveloped Primary Curriculum Framework (Stages 1-4, JI-6th Class)
    ie_primary_areas = [
        ("aistear_early_childhood", "NCCA-AISTEAR", "Aistear Early Childhood Curriculum Framework", "Creatchuraclam na Luath-Óige Aistear", "early_years", "https://curriculumonline.ie/early-childhood/"),
        ("primary_language_english", "NCCA-PLC-EN", "Primary Language Curriculum: English (T1/T2)", "Curaclam Teanga na Bunscoile: Béarla", "primary", "https://curriculumonline.ie/primary/curriculum-areas/primary-language/"),
        ("primary_language_gaeilge", "NCCA-PLC-GA", "Primary Language Curriculum: Gaeilge (T1/T2)", "Curaclam Teanga na Bunscoile: Gaeilge", "primary", "https://curriculumonline.ie/primary/curriculum-areas/primary-language/"),
        ("primary_mathematics", "NCCA-PMC", "Primary Mathematics Curriculum", "Curaclam Matamaitice na Bunscoile", "primary", "https://curriculumonline.ie/primary/curriculum-areas/mathematics/"),
        ("primary_stem_science_tech", "NCCA-STEM", "Primary Science, Technology & Engineering Education", "Oideachas Eolaíochta, Teicneolaíochta agus Innealtóireachta", "primary", "https://curriculumonline.ie/primary/curriculum-areas/stem/"),
        ("primary_social_environmental", "NCCA-SEE", "Primary Social & Environmental Education (History & Geography)", "Oideachas Sóisialta agus Comhshaoil (Stair & Tíreolaíocht)", "primary", "https://curriculumonline.ie/primary/curriculum-areas/social-and-environmental-education/"),
        ("primary_arts_education", "NCCA-ARTS", "Primary Arts Education (Visual Arts, Music, Drama)", "Oideachas Ealaíon (Amharcealaíona, Ceol, Drámaíocht)", "primary", "https://curriculumonline.ie/primary/curriculum-areas/arts-education/"),
        ("primary_wellbeing_pe_sphe", "NCCA-WELL", "Primary Wellbeing (PE & SPHE)", "Folláine (Corpoideachas & OSPS)", "primary", "https://curriculumonline.ie/primary/curriculum-areas/wellbeing/"),
    ]
    for slug, code, name_en, name_ga, stage, url in ie_primary_areas:
        for lang in ("en", "ga"):
            rows.append(
                SubjectRegistryRow(
                    jurisdiction="republic_of_ireland",
                    stage=stage,  # type: ignore[arg-type]
                    subject_slug=slug,
                    board="none",
                    qualification_level="untiered",
                    language=lang,
                    display_name_en=name_en,
                    display_name_local=name_ga,
                    concept=slug.upper(),
                    source_url=url,
                    ncca_spec_code=code,
                    structured_function="b.ExtractIrelandPrimaryCurriculumSpec",
                    source="NCCA_OFFICIAL",
                    status="ACTIVE",
                    first_introduced="2023-09",
                    last_verified="2026-12-07",
                )
            )

    # 2. Junior Cycle (Years 1-3: 18 core subjects + key short courses, EN & GA)
    jc_subjects = [
        ("english", "JC-ENG", "English", "Béarla"),
        ("gaeilge", "JC-GAE", "Gaeilge (T1 & T2)", "Gaeilge (T1 & T2)"),
        ("mathematics", "JC-MAT", "Mathematics", "Matamaitic"),
        ("science", "JC-SCI", "Science", "Eolaíocht"),
        ("history", "JC-HIS", "History", "Stair"),
        ("geography", "JC-GEO", "Geography", "Tíreolaíocht"),
        ("business_studies", "JC-BUS", "Business Studies", "Staidéar Gnó"),
        ("french", "JC-FRE", "French", "Fraincis"),
        ("german", "JC-GER", "German", "Gearmáinis"),
        ("spanish", "JC-SPA", "Spanish", "Spáinnis"),
        ("visual_art", "JC-ART", "Visual Art", "Amharcealaín"),
        ("music", "JC-MUS", "Music", "Ceol"),
        ("home_economics", "JC-HEC", "Home Economics", "Eacnamaíocht Bhaile"),
        ("wood_technology", "JC-WTE", "Wood Technology", "Teicneolaíocht Adhmaid"),
        ("applied_technology", "JC-ATE", "Applied Technology", "Teicneolaíocht Fheidhmeach"),
        ("engineering", "JC-ENGN", "Engineering", "Innealtóireacht"),
        ("graphics", "JC-GRA", "Graphics", "Grafaic"),
        ("religious_education", "JC-REL", "Religious Education", "Oideachas Reiligiúnach"),
        ("coding_short_course", "JC-SC-COD", "Coding (Short Course)", "Códú (Gearrchúrsa)"),
        ("cspe_short_course", "JC-SC-CSPE", "Civic, Social & Political Education", "Oideachas Saoránachta, Sóisialta agus Polaitiúil"),
        ("sphe_short_course", "JC-SC-SPHE", "Social, Personal & Health Education", "Oideachas Sóisialta, Pearsanta agus Sláinte"),
        ("digital_media_literacy", "JC-SC-DML", "Digital Media Literacy", "Litearthacht sna Meáin Dhigiteacha"),
    ]
    for slug, code, name_en, name_ga in jc_subjects:
        for lang in ("en", "ga"):
            rows.append(
                SubjectRegistryRow(
                    jurisdiction="republic_of_ireland",
                    stage="junior_cycle",
                    subject_slug=slug,
                    board="none",
                    qualification_level="untiered",
                    language=lang,
                    display_name_en=f"Junior Cycle {name_en}",
                    display_name_local=name_ga,
                    concept=slug.upper(),
                    source_url=f"https://curriculumonline.ie/junior-cycle/junior-cycle-subjects/{slug.replace('_', '-')}/",
                    ncca_spec_code=code,
                    structured_function="b.ExtractIrelandJCSyllabus",
                    source="NCCA_OFFICIAL",
                    status="ACTIVE",
                    first_introduced="2017-09",
                    last_verified="2026-12-07",
                )
            )

    # 2b. Transition Year (Senior Cycle Year 4 — English-medium & bilingual Programme Statement + core modules)
    ty_modules = [
        ("programme_statement", "TY-PROG-2024", "Transition Year Programme Statement", "Ráiteas Chlár na hIdirbhliana", "https://ncca.ie/en/senior-cycle/programmes-and-key-skills/transition-year/"),
        ("english", "TY-ENG", "Transition Year English (Literature, Media, Drama & Extended Writing)", "Béarla na hIdirbhliana", "https://curriculumonline.ie/senior-cycle/transition-year/"),
        ("mathematics", "TY-MAT", "Transition Year Mathematics & Applied Problem Solving", "Matamaitic na hIdirbhliana", "https://curriculumonline.ie/senior-cycle/transition-year/"),
        ("science_stem", "TY-STEM", "Transition Year STEM & Scientific Inquiry", "Eolaíocht & STEM na hIdirbhliana", "https://curriculumonline.ie/senior-cycle/transition-year/"),
        ("digital_literacy_ai", "TY-DIG", "Transition Year Digital Literacy, Coding & Data", "Litearthacht Dhigiteach na hIdirbhliana", "https://curriculumonline.ie/senior-cycle/transition-year/"),
        ("work_enterprise_civic", "TY-WORK", "Transition Year Work Experience, Enterprise & Civic Engagement", "Taithí Oibre & Fiontraíocht na hIdirbhliana", "https://curriculumonline.ie/senior-cycle/transition-year/"),
    ]
    for slug, code, name_en, name_ga, url in ty_modules:
        rows.append(
            SubjectRegistryRow(
                jurisdiction="republic_of_ireland",
                stage="transition_year",
                subject_slug=slug,
                board="none",
                qualification_level="ty",
                language="en",
                display_name_en=name_en,
                display_name_local=name_ga,
                concept=f"TY_{slug.upper()}",
                source_url=url,
                ncca_spec_code=code,
                structured_function="b.ExtractCurriculumSyllabus",
                source="NCCA_OFFICIAL",
                status="ACTIVE",
                first_introduced="2024-09",
                last_verified="2026-12-08",
            )
        )

    # 3. Senior Cycle / Leaving Certificate (Core + STEM + Humanities + Languages + Ukrainian 570, HL & OL, EN & GA)
    lc_subjects = [
        ("english", "LC002", "English", "Béarla"),
        ("gaeilge", "LC001", "Gaeilge", "Gaeilge"),
        ("mathematics", "LC003", "Mathematics", "Matamaitic"),
        ("applied_mathematics", "LC028", "Applied Mathematics", "Matamaitic Fheidhmeach"),
        ("biology", "LC024", "Biology (incl. 2027 60/40 AAC)", "Bitheolaíocht"),
        ("chemistry", "LC022", "Chemistry (incl. 2027 60/40 AAC)", "Ceimic"),
        ("physics", "LC023", "Physics (incl. 2027 60/40 AAC)", "Fisic"),
        ("computer_science", "LC037", "Computer Science", "Ríomheolaíocht"),
        ("agricultural_science", "LC025", "Agricultural Science", "Eolaíocht Talmhaíochta"),
        ("history", "LC004", "History", "Stair"),
        ("geography", "LC005", "Geography", "Tíreolaíocht"),
        ("politics_and_society", "LC039", "Politics & Society", "Polaitíocht & Sochaí"),
        ("business", "LC027", "Business", "Gnó"),
        ("accounting", "LC033", "Accounting", "Cuntasaíocht"),
        ("economics", "LC026", "Economics", "Eacnamaíocht"),
        ("art", "LC050", "Art", "Ealaín"),
        ("music", "LC030_M", "Music", "Ceol"),
        ("french", "LC013", "French", "Fraincis"),
        ("german", "LC014", "German", "Gearmáinis"),
        ("spanish", "LC015", "Spanish", "Spáinnis"),
        ("home_economics", "LC028_HE", "Home Economics", "Eacnamaíocht Bhaile"),
        ("engineering", "LC032", "Engineering", "Innealtóireacht"),
        ("construction_studies", "LC035", "Construction Studies", "Staidéar Foirgníochta"),
        ("design_communication_graphics", "LC031", "Design & Communication Graphics", "Dearadh & Grafaic Cumarsáide"),
        ("physical_education", "LC036", "Physical Education", "Corpoideachas"),
        ("ukrainian", "LC570", "Ukrainian (SEC Subject 570)", "Úcráinis"),
    ]
    for slug, code, name_en, name_ga in lc_subjects:
        for ql in ("hl", "ol"):
            for lang in ("en", "ga"):
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="republic_of_ireland",
                        stage="leaving_certificate",
                        subject_slug=slug,
                        board="none",
                        qualification_level=ql,
                        language=lang,
                        display_name_en=f"Leaving Certificate {name_en}",
                        display_name_local=name_ga,
                        concept=slug.upper(),
                        source_url=f"https://curriculumonline.ie/senior-cycle/senior-cycle-subjects/{slug.replace('_', '-')}/",
                        ncca_spec_code=code,
                        structured_function="b.ExtractUnifiedCurriculumDocument",
                        source="NCCA_SEC_OFFICIAL",
                        status="ACTIVE",
                        first_introduced="2020-09",
                        last_verified="2026-12-07",
                    )
                )
    return rows


# Back-compat alias expected by legacy callers
load_ireland_subjects = load_republic_of_ireland_subjects


def load_england_subjects() -> list[SubjectRegistryRow]:
    """England (DfE, UK NCCE, AQA, OCR, Pearson Edexcel) — English (`en`) Primary (EYFS/KS1/KS2) & Secondary (KS3/GCSE/A-Level)."""
    rows: list[SubjectRegistryRow] = []

    # 1. EYFS & Primary National Curriculum (KS1 Years 1-2 & KS2 Years 3-6) + Lower Secondary (KS3 Years 7-9)
    nc_subjects = [
        ("english", "English (Reading, Writing, Phonics & Spoken Language)"),
        ("mathematics", "Mathematics"),
        ("science", "Science"),
        ("computing", "Computing (DfE & UK NCCE Teach Computing)"),
        ("history", "History"),
        ("geography", "Geography"),
        ("art_and_design", "Art and Design"),
        ("design_and_technology", "Design and Technology"),
        ("music", "Music"),
        ("physical_education", "Physical Education"),
        ("languages", "Languages (KS2/KS3 Modern & Ancient Foreign Languages)"),
        ("citizenship_pshe", "Citizenship, RSHE & PSHE"),
    ]
    rows.append(
        SubjectRegistryRow(
            jurisdiction="england",
            stage="early_years",
            subject_slug="eyfs_statutory_framework",
            board="none",
            qualification_level="untiered",
            language="en",
            display_name_en="Early Years Foundation Stage (EYFS) Statutory Framework",
            concept="EYFS",
            source_url="https://www.gov.uk/government/publications/early-years-foundation-stage-framework--2",
            structured_function="b.ExtractEnglandPrimaryCurriculum",
            source="DFE_GOV_UK_OFFICIAL",
            status="ACTIVE",
            first_introduced="2021-09",
            last_verified="2026-12-07",
        )
    )
    for stage, url_suffix, structured_fn in (
        ("ks1", "national-curriculum-in-england-primary-curriculum", "b.ExtractEnglandPrimaryCurriculum"),
        ("ks2", "national-curriculum-in-england-primary-curriculum", "b.ExtractEnglandPrimaryCurriculum"),
        ("ks3", "national-curriculum-in-england-secondary-curriculum", "b.ExtractEnglandKS3Curriculum"),
    ):
        for slug, title in nc_subjects:
            if slug == "languages" and stage == "ks1":
                continue
            url = (
                f"https://teachcomputing.org/curriculum/{stage}"
                if slug == "computing"
                else f"https://www.gov.uk/government/publications/{url_suffix}"
            )
            rows.append(
                SubjectRegistryRow(
                    jurisdiction="england",
                    stage=stage,  # type: ignore[arg-type]
                    subject_slug=slug,
                    board="none",
                    qualification_level="untiered",
                    language="en",
                    display_name_en=f"England {stage.upper()} {title}",
                    concept=slug.upper(),
                    source_url=url,
                    structured_function=structured_fn,
                    source="UK_NCCE_OFFICIAL" if slug == "computing" else "DFE_GOV_UK_OFFICIAL",
                    status="ACTIVE",
                    first_introduced="2014-09",
                    last_verified="2026-12-07",
                )
            )

    # 2. Upper Secondary Qualifications: GCSE (9-1) & GCE A-Level across AQA, OCR, and Pearson Edexcel
    qual_subjects = [
        ("english_language", "English Language"),
        ("english_literature", "English Literature"),
        ("mathematics", "Mathematics"),
        ("further_mathematics", "Further Mathematics"),
        ("biology", "Biology"),
        ("chemistry", "Chemistry"),
        ("physics", "Physics"),
        ("combined_science", "Combined Science"),
        ("computer_science", "Computer Science"),
        ("history", "History"),
        ("geography", "Geography"),
        ("economics", "Economics"),
        ("business", "Business"),
        ("psychology", "Psychology"),
        ("sociology", "Sociology"),
        ("french", "French"),
        ("german", "German"),
        ("spanish", "Spanish"),
        ("art_and_design", "Art and Design"),
        ("music", "Music"),
        ("physical_education", "Physical Education"),
        ("religious_studies", "Religious Studies"),
        ("ukrainian", "Ukrainian (AQA GCSE Parity)"),
    ]
    board_urls = {
        "aqa": ("AQA_OFFICIAL", "https://www.aqa.org.uk/subjects/{slug}"),
        "ocr": ("OCR_OFFICIAL", "https://www.ocr.org.uk/qualifications/by-subject/{slug}/"),
        "edexcel": ("EDEXCEL_OFFICIAL", "https://qualifications.pearson.com/en/qualifications/edexcel-gcses/{slug}.html"),
    }
    for slug, title in qual_subjects:
        for stage in ("gcse", "a_level"):
            if slug in ("combined_science", "ukrainian") and stage == "a_level":
                continue
            for board, (src_tag, url_tmpl) in board_urls.items():
                if slug == "ukrainian" and board != "aqa":
                    continue
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="england",
                        stage=stage,  # type: ignore[arg-type]
                        subject_slug=slug,
                        board=board,  # type: ignore[arg-type]
                        qualification_level="higher_tier" if stage == "gcse" else "untiered",
                        language="en",
                        display_name_en=f"{board.upper()} {stage.upper()} {title}",
                        concept=slug.upper(),
                        source_url=url_tmpl.format(slug=slug.replace("_", "-")),
                        structured_function="b.ExtractEnglandCanonicalQualSpec",
                        source=src_tag,
                        status="ACTIVE",
                        first_introduced="2016-09",
                        last_verified="2026-12-07",
                    )
                )
    return rows


def load_northern_ireland_subjects() -> list[SubjectRegistryRow]:
    """Northern Ireland (CCEA, DENI, Comhairle na Gaelscolaíochta, Ulster-Scots Agency) — `en`, `ga`, & `uls`."""
    rows: list[SubjectRegistryRow] = []

    # 1. Primary (Foundation Stage, KS1, KS2) & Lower Secondary (KS3) in English (`en`) and Irish-Medium (`ga`)
    ni_areas = [
        ("language_and_literacy", "Language and Literacy", "Teanga agus Litearthacht"),
        ("mathematics_and_numeracy", "Mathematics and Numeracy", "Matamaitic agus Uimhearthacht"),
        ("the_world_around_us", "The World Around Us (Science, History, Geography)", "An Domhan Thart Orainn"),
        ("the_arts", "The Arts (Art, Music, Drama)", "Na hEalaíona"),
        ("pdmu", "Personal Development and Mutual Understanding", "Forbairt Phearsanta agus Comhthuiscint"),
        ("physical_education", "Physical Education", "Corpoideachas"),
    ]
    for stage, path_seg, structured_fn in (
        ("foundation", "foundation-stage", "b.ExtractNIPrimaryCurriculum"),
        ("ks1", "key-stage-1", "b.ExtractNIPrimaryCurriculum"),
        ("ks2", "key-stage-2", "b.ExtractNIPrimaryCurriculum"),
        ("ks3", "key-stage-3", "b.ExtractNIKS3Curriculum"),
    ):
        for slug, name_en, name_ga in ni_areas:
            for lang in ("en", "ga"):
                url = (
                    "https://ccea.org.uk/curriculum/irish-medium"
                    if lang == "ga"
                    else f"https://ccea.org.uk/learning-resources/northern-ireland-curriculum-primary/{path_seg}"
                )
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="northern_ireland",
                        stage=stage,  # type: ignore[arg-type]
                        subject_slug=slug,
                        board="ccea",
                        qualification_level="untiered",
                        language=lang,
                        display_name_en=f"NI {stage.upper()} {name_en}",
                        display_name_local=name_ga if lang == "ga" else None,
                        concept=slug.upper(),
                        source_url=url,
                        structured_function="b.ExtractNIGaeloideachasCurriculum" if lang == "ga" else structured_fn,
                        source="CCEA_CNAG_OFFICIAL" if lang == "ga" else "CCEA_OFFICIAL",
                        status="ACTIVE",
                        first_introduced="2007-09",
                        last_verified="2026-12-07",
                    )
                )

    # 2. Ulster-Scots (`uls`) Primary & KS3 Language, Literature & Cultural Heritage
    for stage in ("primary", "ks3"):
        rows.append(
            SubjectRegistryRow(
                jurisdiction="northern_ireland",
                stage=stage,  # type: ignore[arg-type]
                subject_slug="ulster_scots_language_heritage",
                board="ccea",
                qualification_level="untiered",
                language="uls",
                display_name_en=f"NI {stage.upper()} Ulster-Scots Language, Heritage & Literature",
                display_name_local="Ulster-Scotsleid an Heirskip",
                concept="ULSTER_SCOTS",
                source_url="https://www.ulsterscotsagency.com/education/",
                structured_function="b.ExtractNIUlsterScotsResource",
                source="ULSTER_SCOTS_AGENCY_DENI",
                status="ACTIVE",
                first_introduced="2015-09",
                last_verified="2026-12-07",
            )
        )

    # 3. Upper Secondary: CCEA GCSE & GCE A-Level (`en` + `ga` for Irish/Gaeilge/Irish-medium)
    ccea_subjects = [
        ("english_language", "English Language", ("en",)),
        ("english_literature", "English Literature", ("en",)),
        ("mathematics", "Mathematics", ("en", "ga")),
        ("further_mathematics", "Further Mathematics", ("en",)),
        ("biology", "Biology", ("en",)),
        ("chemistry", "Chemistry", ("en",)),
        ("physics", "Physics", ("en",)),
        ("digital_technology_computing", "Digital Technology (Computing)", ("en",)),
        ("gaeilge_irish_medium", "Gaeilge (Irish-Medium T1)", ("ga",)),
        ("irish_l2", "Irish (Second Language L2)", ("en", "ga")),
        ("history", "History", ("en", "ga")),
        ("geography", "Geography", ("en",)),
        ("government_and_politics", "Government and Politics", ("en",)),
        ("business_studies", "Business Studies", ("en",)),
        ("economics", "Economics", ("en",)),
        ("art_and_design", "Art and Design", ("en",)),
        ("music", "Music", ("en",)),
        ("moving_image_arts", "Moving Image Arts", ("en",)),
        ("french", "French", ("en",)),
        ("spanish", "Spanish", ("en",)),
        ("religious_studies", "Religious Studies", ("en",)),
    ]
    for slug, title, langs in ccea_subjects:
        for stage, path_seg in (("gcse", "key-stage-4/gcse"), ("a_level", "post-16/gce")):
            for lang in langs:
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="northern_ireland",
                        stage=stage,  # type: ignore[arg-type]
                        subject_slug=slug,
                        board="ccea",
                        qualification_level="untiered",
                        language=lang,
                        display_name_en=f"CCEA {stage.upper()} {title}",
                        concept=slug.upper(),
                        source_url=f"https://ccea.org.uk/{path_seg}/subjects/gce-{slug.replace('_', '-')}" if stage == "a_level" else f"https://ccea.org.uk/{path_seg}/subjects/gcse-{slug.replace('_', '-')}",
                        structured_function="b.ExtractCCEASyllabus",
                        source="CCEA_OFFICIAL",
                        status="ACTIVE",
                        first_introduced="2017-09",
                        last_verified="2026-12-07",
                    )
                )
    return rows


def load_scotland_subjects() -> list[SubjectRegistryRow]:
    """Scotland (Education Scotland, SQA, Stòrlann, Scots Language Centre) — `en`, `gd` (Gàidhlig), & `sco` (Scots)."""
    rows: list[SubjectRegistryRow] = []

    # 1. CfE Broad General Education: Primary (Early, First, Second Level: Pre-school & P1-P7) & Lower Secondary (Third/Fourth Level: S1-S3)
    cfe_areas = [
        ("languages_literacy", "Languages and Literacy", "Cànanan agus Litearthachd", "Leids an Literacy"),
        ("mathematics_numeracy", "Mathematics and Numeracy", "Matamataig agus Àireamhachd", "Mathematics an Numeracy"),
        ("sciences", "Sciences", "Saidheansan", "Sciences"),
        ("social_studies", "Social Studies", "Cuspairean Sòisealta", "Social Studies"),
        ("technologies", "Technologies", "Teicneòlasan", "Technologies"),
        ("expressive_arts", "Expressive Arts", "Na h-Ealain Chruthachail", "Expressive Airts"),
        ("health_and_wellbeing", "Health and Wellbeing", "Slàinte agus Sunnd", "Hailth an Weelbein"),
        ("religious_and_moral_education", "Religious and Moral Education", "Foghlam Creideimh agus Moralta", "Releegious an Moral Eddication"),
    ]
    for stage in ("cfe_early_second_primary", "cfe_third_fourth_bge"):
        for slug, name_en, name_gd, name_sco in cfe_areas:
            for lang, local_name, url, structured_fn, src_tag in (
                ("en", None, f"https://education.gov.scot/curriculum-for-excellence/curriculum-areas/{slug.replace('_', '-')}/", "b.ExtractScotlandCfECurriculum", "EDUCATION_SCOTLAND_OFFICIAL"),
                ("gd", name_gd, "https://www.storlann.co.uk/feumalachdan-sgoile/", "b.ExtractScotlandGMECurriculum", "EDUCATION_SCOTLAND_STORLANN"),
                ("sco", name_sco, "https://www.scotslanguage.com/learning", "b.ExtractScotlandScotsLanguageSpec", "EDUCATION_SCOTLAND_SCOTS"),
            ):
                if lang == "sco" and slug not in ("languages_literacy", "social_studies", "expressive_arts"):
                    continue
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="scotland",
                        stage=stage,  # type: ignore[arg-type]
                        subject_slug=slug,
                        board="none",
                        qualification_level="untiered",
                        language=lang,  # type: ignore[arg-type]
                        display_name_en=f"Scotland CfE ({stage}) {name_en}",
                        display_name_local=local_name,
                        concept=slug.upper(),
                        source_url=url,
                        structured_function=structured_fn,
                        source=src_tag,
                        status="ACTIVE",
                        first_introduced="2010-08",
                        last_verified="2026-12-07",
                    )
                )

    # 2. Senior Phase SQA Qualifications (National 3, National 4, National 5, Higher, Advanced Higher)
    sqa_subjects = [
        ("english", "English", ("en",)),
        ("mathematics", "Mathematics", ("en", "gd")),
        ("applications_of_mathematics", "Applications of Mathematics", ("en",)),
        ("biology", "Biology", ("en",)),
        ("human_biology", "Human Biology", ("en",)),
        ("chemistry", "Chemistry", ("en",)),
        ("physics", "Physics", ("en",)),
        ("computing_science", "Computing Science", ("en",)),
        ("history", "History", ("en", "gd")),
        ("geography", "Geography", ("en", "gd")),
        ("modern_studies", "Modern Studies", ("en",)),
        ("business_management", "Business Management", ("en",)),
        ("accounting", "Accounting", ("en",)),
        ("economics", "Economics", ("en",)),
        ("art_and_design", "Art and Design", ("en",)),
        ("music", "Music", ("en",)),
        ("drama", "Drama", ("en",)),
        ("design_and_manufacture", "Design and Manufacture", ("en",)),
        ("engineering_science", "Engineering Science", ("en",)),
        ("physical_education", "Physical Education", ("en",)),
        ("french", "French", ("en",)),
        ("german", "German", ("en",)),
        ("spanish", "Spanish", ("en",)),
        ("gaidhlig_fluent", "Gàidhlig (Fluent / GME)", ("gd",)),
        ("gaelic_learners", "Gaelic (Learners)", ("gd", "en")),
    ]
    for slug, title, langs in sqa_subjects:
        for stage in ("national_4", "national_5", "higher", "advanced_higher"):
            for lang in langs:
                rows.append(
                    SubjectRegistryRow(
                        jurisdiction="scotland",
                        stage=stage,  # type: ignore[arg-type]
                        subject_slug=slug,
                        board="sqa",
                        qualification_level="untiered",
                        language=lang,  # type: ignore[arg-type]
                        display_name_en=f"SQA {stage.replace('_', ' ').title()} {title}",
                        concept=slug.upper(),
                        source_url=f"https://www.sqa.org.uk/sqa/subjects/{slug.replace('_', '-')}.html",
                        structured_function="b.ExtractScotlandSyllabus",
                        source="SQA_OFFICIAL",
                        status="ACTIVE",
                        first_introduced="2014-08",
                        last_verified="2026-12-07",
                    )
                )

    # SQA Scots Language Award (SCQF Levels 3-6 -> National 3, National 4, National 5, Higher)
    for stage in ("national_3", "national_4", "national_5", "higher"):
        rows.append(
            SubjectRegistryRow(
                jurisdiction="scotland",
                stage=stage,  # type: ignore[arg-type]
                subject_slug="scots_language_award",
                board="sqa",
                qualification_level="untiered",
                language="sco",
                display_name_en=f"SQA Scots Language Award ({stage.replace('_', ' ').title()})",
                display_name_local=" Duaisean Cànain na h-Alba / Scots Leid Awaird",
                concept="SCOTS_LANGUAGE",
                source_url="https://www.sqa.org.uk/sqa/70056.html",
                structured_function="b.ExtractScotlandScotsLanguageSpec",
                source="SQA_OFFICIAL",
                status="ACTIVE",
                first_introduced="2014-08",
                last_verified="2026-12-07",
            )
        )
    return rows


def load_wales_subjects() -> list[SubjectRegistryRow]:
    """Tier-2 Foundation: Wales (Hwb Curriculum for Wales Progression Steps 1-5 & WJEC, `en` & `cy`)."""
    rows: list[SubjectRegistryRow] = []
    for slug, title_en, title_cy in (
        ("languages_literacy_communication", "Languages, Literacy and Communication", "Ieithoedd, Llythrennedd a Chyfathrebu"),
        ("mathematics_numeracy", "Mathematics and Numeracy", "Mathemateg a Rhifedd"),
        ("science_technology", "Science and Technology", "Gwyddoniaeth a Thechnoleg"),
        ("humanities", "Humanities", "Dyniaethau"),
        ("health_wellbeing", "Health and Well-being", "Iechyd a Llesiant"),
        ("expressive_arts", "Expressive Arts", "Y Celfyddydau Mynegiannol"),
    ):
        for lang in ("en", "cy"):
            rows.append(
                SubjectRegistryRow(
                    jurisdiction="wales",
                    stage="cfw_progression",
                    subject_slug=slug,
                    board="wjec",
                    qualification_level="untiered",
                    language=lang,
                    display_name_en=f"Curriculum for Wales: {title_en}",
                    display_name_local=title_cy if lang == "cy" else None,
                    concept=slug.upper(),
                    source_url=f"https://hwb.gov.wales/curriculum-for-wales/{slug.replace('_', '-')}/",
                    structured_function="b.ExtractWalesCfWSpec",
                    source="HWB_GOV_WALES_OFFICIAL",
                    status="ACTIVE",
                    first_introduced="2022-09",
                    last_verified="2026-12-07",
                )
            )
    return rows


def load_isle_of_man_subjects() -> list[SubjectRegistryRow]:
    """Tier-2 Foundation: Isle of Man DESC Primary & Secondary (`en`, `gv`)."""
    return [
        SubjectRegistryRow(
            jurisdiction="isle_of_man",
            stage=stage,  # type: ignore[arg-type]
            subject_slug=slug,
            board="none",
            qualification_level="untiered",
            language=lang,  # type: ignore[arg-type]
            display_name_en=title,
            concept=slug.upper(),
            source_url="https://www.gov.im/categories/education-training-and-careers/curriculum/",
            structured_function="b.ExtractUnifiedCurriculumDocument",
            source="IOM_DESC_OFFICIAL",
            status="ACTIVE",
            first_introduced="2018-09",
            last_verified="2026-12-07",
        )
        for stage in ("primary", "ks3", "gcse")
        for slug, title, lang in (
            ("english", "Isle of Man English", "en"),
            ("mathematics", "Isle of Man Mathematics", "en"),
            ("science", "Isle of Man Science", "en"),
            ("manx_gaelg", "Manx Gaelic (Gaelg)", "gv"),
        )
    ]


def load_jersey_subjects() -> list[SubjectRegistryRow]:
    """Tier-2 Foundation: Jersey Curriculum Primary & Secondary (`en`, `nrf`)."""
    return [
        SubjectRegistryRow(
            jurisdiction="jersey",
            stage=stage,  # type: ignore[arg-type]
            subject_slug=slug,
            board="none",
            qualification_level="untiered",
            language=lang,  # type: ignore[arg-type]
            display_name_en=title,
            concept=slug.upper(),
            source_url="https://www.gov.je/Education/Schools/Curriculum/Pages/index.aspx",
            structured_function="b.ExtractUnifiedCurriculumDocument",
            source="GOV_JE_OFFICIAL",
            status="ACTIVE",
            first_introduced="2018-09",
            last_verified="2026-12-07",
        )
        for stage in ("primary", "ks3", "gcse")
        for slug, title, lang in (
            ("english", "Jersey Curriculum English", "en"),
            ("mathematics", "Jersey Curriculum Mathematics", "en"),
            ("science", "Jersey Curriculum Science", "en"),
            ("jerriais", "Jèrriais Language & Culture", "nrf"),
        )
    ]


def load_guernsey_subjects() -> list[SubjectRegistryRow]:
    """Tier-2 Foundation: Bailiwick of Guernsey Curriculum (`en`, `nrf`)."""
    return [
        SubjectRegistryRow(
            jurisdiction="guernsey",
            stage=stage,  # type: ignore[arg-type]
            subject_slug=slug,
            board="none",
            qualification_level="untiered",
            language=lang,  # type: ignore[arg-type]
            display_name_en=title,
            concept=slug.upper(),
            source_url="https://www.gov.gg/curriculum",
            structured_function="b.ExtractUnifiedCurriculumDocument",
            source="GOV_GG_OFFICIAL",
            status="ACTIVE",
            first_introduced="2018-09",
            last_verified="2026-12-07",
        )
        for stage in ("primary", "ks3", "gcse")
        for slug, title, lang in (
            ("english", "Bailiwick of Guernsey English", "en"),
            ("mathematics", "Bailiwick of Guernsey Mathematics", "en"),
            ("science", "Bailiwick of Guernsey Science", "en"),
            ("guernesiais", "Guernésiais Language & Culture", "nrf"),
        )
    ]


def load_all_british_isles_subjects() -> list[SubjectRegistryRow]:
    """Return every canonical Primary & Secondary British Isles SubjectRegistryRow across all 8 subnations."""
    rows: list[SubjectRegistryRow] = []
    for fn in (
        load_republic_of_ireland_subjects,
        load_england_subjects,
        load_northern_ireland_subjects,
        load_scotland_subjects,
        load_wales_subjects,
        load_isle_of_man_subjects,
        load_jersey_subjects,
        load_guernsey_subjects,
    ):
        rows.extend(fn())
    return rows


def seed_registry() -> dict[str, int]:
    """Seed all 8 British Isles subnations into DuckLake / MotherDuck via _ibis_conn()."""
    counts: dict[str, int] = {}
    loaders = [
        ("republic_of_ireland", load_republic_of_ireland_subjects),
        ("england", load_england_subjects),
        ("northern_ireland", load_northern_ireland_subjects),
        ("scotland", load_scotland_subjects),
        ("wales", load_wales_subjects),
        ("isle_of_man", load_isle_of_man_subjects),
        ("jersey", load_jersey_subjects),
        ("guernsey", load_guernsey_subjects),
    ]
    conn = _ibis_conn()
    try:
        for jurisdiction, loader_fn in loaders:
            inserted = 0
            for row in loader_fn():
                try:
                    insert_subject(row, conn=conn)
                    inserted += 1
                except Exception as exc:
                    logger.warning("seed_registry: failed to insert %s: %s", row.subject_slug, exc)
            counts[jurisdiction] = inserted
    finally:
        if hasattr(conn, "close"):
            conn.close()
    return counts


__all__ = [
    "SUBNATION_SLUGS",
    "load_all_british_isles_subjects",
    "load_england_subjects",
    "load_guernsey_subjects",
    "load_ireland_subjects",
    "load_isle_of_man_subjects",
    "load_jersey_subjects",
    "load_northern_ireland_subjects",
    "load_republic_of_ireland_subjects",
    "load_scotland_subjects",
    "load_wales_subjects",
    "seed_registry",
]
