# `LEGACY_ALIASES.md` — `cocoindex_flows/` Canonical Module Move Map

All historical 18-subtree module paths remain 100% importable via thin re-export shims (`# not-a-flow: legacy re-export shim` + `__canonical_module__ = "cocoindex_flows.<canonical>"`). Static conformance checks (`check_module(...)` in [`infrastructure/cocoindex_v1_conformance.py`](local/cocoindex_v1_conformance.py)) automatically follow `__canonical_module__` to validate the canonical implementation.

## 1. Media (`media_intel/`, `tuatha_media_intel/`, `media/*`) -> `cocoindex_flows/media/`

| Legacy Import Path (Shim Retained) | Canonical Module Path |
|:--|:--|
| `cocoindex_flows.media_intel.media_descriptors` | [`cocoindex_flows/media/descriptors.py`](tuatha/descriptors.py) |
| `cocoindex_flows.media_intel.cross_medium_compare` | [`cocoindex_flows/media/cross_medium_compare.py`](tuatha/cross_medium_compare.py) |
| `cocoindex_flows.media.media_power_embedding` | [`cocoindex_flows/media/power_descriptors.py`](tuatha/power_descriptors.py) |
| `cocoindex_flows.media.comic_scholarship_embedding` | [`cocoindex_flows/media/comic_scholarship.py`](tuatha/comic_scholarship.py) |
| `cocoindex_flows.media.wheel_of_time_embedding` | [`cocoindex_flows/media/wheel_of_time.py`](tuatha/wheel_of_time.py) |
| `cocoindex_flows.media.retro_design_embedding` | [`cocoindex_flows/media/retro_design.py`](tuatha/retro_design.py) |
| `cocoindex_flows.media.image_generation_flow` | [`cocoindex_flows/media/image_generation.py`](tuatha/image_generation.py) |
| `cocoindex_flows.media.{gaeilge,cymraeg,gaidhlig,gaelg,kernewek}.asset_index` | [`cocoindex_flows/media/celtic_assets.py`](tuatha/celtic_assets.py) |
| `cocoindex_flows.tuatha_media_intel.ingestors.{anam_particles,comic_particles,gba_magic,hades_boons}` | [`cocoindex_flows/media/tuatha/`](tuatha/__init__.py) |
| `cocoindex_flows.media.apple_photos_{chunks,metadata,geospatial}` | [`cocoindex_flows/media/apple_photos/`](local/apple_photos/__init__.py) |

## 2. Portfolio & Cultural Heritage (`cv/`, `portfolio/*`, `celtic/mythology_embedding`) -> `portfolio/` & `cultural_heritage/`

| Legacy Import Path (Shim Retained) | Canonical Module Path |
|:--|:--|
| `cocoindex_flows.cv.cv_credentials_embedding` | [`cocoindex_flows/portfolio/credentials.py`](local/portfolio/credentials.py) |
| `cocoindex_flows.media.cv_embedding` | [`cocoindex_flows/portfolio/cv_segments.py`](local/portfolio/cv_segments.py) |
| `cocoindex_flows.media.artwork_embedding` | [`cocoindex_flows/portfolio/artwork.py`](local/portfolio/artwork.py) |
| `cocoindex_flows.infrastructure.academic_history_flow` | [`cocoindex_flows/portfolio/academic_history.py`](local/portfolio/academic_history.py) |
| `cocoindex_flows.portfolio.culture_heritage_embedding` / `cocoindex_flows.cultural_heritage.embedding` | [`cocoindex_flows/cultural_heritage/culture_claims.py`](ciancheiltis/culture_claims.py) |
| `cocoindex_flows.portfolio.heritage_embedding` | [`cocoindex_flows/cultural_heritage/heritage_sites.py`](ciancheiltis/heritage_sites.py) |
| `cocoindex_flows.corpus.duchas_embedding` | [`cocoindex_flows/cultural_heritage/duchas.py`](ciancheiltis/duchas.py) |
| `cocoindex_flows.cultural_heritage.hidden_heritages_embedding` | [`cocoindex_flows/cultural_heritage/hidden_heritages.py`](ciancheiltis/hidden_heritages.py) |
| `cocoindex_flows.cultural_heritage.celtic_mythology_embedding` / `cocoindex_flows.celtic.mythology_embedding` | [`cocoindex_flows/cultural_heritage/celtic_mythology.py`](ciancheiltis/celtic_mythology.py) |

## 3. Languages (`celtic/`, `vernacular/`, `canuint`, `tg4_foghlaim`) -> `cocoindex_flows/languages/`

| Legacy Import Path (Shim Retained) | Canonical Module Path |
|:--|:--|
| `cocoindex_flows.celtic.caighdean_postprocessor` | [`cocoindex_flows/languages/caighdean.py`](ciancheiltis/caighdean.py) |
| `cocoindex_flows.celtic.multilingual` | [`cocoindex_flows/languages/multilingual.py`](ciancheiltis/multilingual.py) |
| `cocoindex_flows.celtic.gaeilge_embedding` | [`cocoindex_flows/languages/gaeilge.py`](ciancheiltis/gaeilge.py) |
| `cocoindex_flows.celtic.curriculum_embedding` | [`cocoindex_flows/languages/celtic_curriculum.py`](ciancheiltis/celtic_curriculum.py) |
| `cocoindex_flows.celtic.gaois_embedding` | [`cocoindex_flows/languages/gaois.py`](ciancheiltis/gaois.py) |
| `cocoindex_flows.celtic.ud_celtic_embedding` | [`cocoindex_flows/languages/ud_celtic.py`](ciancheiltis/ud_celtic.py) |
| `cocoindex_flows.british_isles.republic_of_ireland.canuint_embedding` | [`cocoindex_flows/languages/canuint.py`](ciancheiltis/canuint.py) |
| `cocoindex_flows.media.tg4_foghlaim_embedding` | [`cocoindex_flows/languages/tg4_foghlaim.py`](ciancheiltis/tg4_foghlaim.py) |
| `cocoindex_flows.vernacular.vernacular_factory` | [`cocoindex_flows/languages/vernacular_factory.py`](ciancheiltis/vernacular_factory.py) |
| `cocoindex_flows.vernacular.<slug>_embedding` | `cocoindex_flows/languages/<slug>.py` |

## 4. Curriculum, Tertiary & Law (`biep_parity/`, `british_isles/`, `uk_ncce/`, `education/`, `subjects/`) -> `cocoindex_flows/curriculum/`

| Legacy Import Path (Shim Retained) | Canonical Module Path |
|:--|:--|
| `cocoindex_flows.biep_parity.{4_stage_extraction,four_stage_extraction}` | [`cocoindex_flows/curriculum/four_stage_extraction.py`](curriculum/four_stage_extraction.py) |
| `cocoindex_flows.biep_parity.4_stage_factory` | [`cocoindex_flows/curriculum/four_stage_factory.py`](curriculum/four_stage_factory.py) |
| `cocoindex_flows.biep_parity.{structured_cocoindex_integration,structured_runtime_integration}` | [`cocoindex_flows/curriculum/structured_extraction_bridge.py`](curriculum/structured_extraction_bridge.py) |
| `cocoindex_flows.biep_parity.bi_factory` / `cocoindex_flows.british_isles._education_factory` | [`cocoindex_flows/curriculum/_factory.py`](curriculum/_factory.py) |
| `cocoindex_flows.biep_parity.{ireland_lc_factory,lc_subject_embedding}` / `cocoindex_flows.subjects.lc_subject_embedding` | [`cocoindex_flows/curriculum/ireland/lc_subjects.py`](british_isles/republic_of_ireland/education/lc_subjects.py) |
| `cocoindex_flows.british_isles.republic_of_ireland.education.{aistear,primary,junior_cycle,leaving_certificate}_embedding` | [`cocoindex_flows/curriculum/ireland/`](british_isles/republic_of_ireland/education/__init__.py) |
| `cocoindex_flows.british_isles.england.education.{primary_ks1_ks2,secondary_ks3,gcse_alevel}_embedding` | [`cocoindex_flows/curriculum/england/`](british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/education/__init__.py) |
| `cocoindex_flows.british_isles.england.{aqa_education,edexcel_education,ocr_education,ncce_computing}_embedding` | [`cocoindex_flows/curriculum/england/`](british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/education/__init__.py) |
| `cocoindex_flows.uk_ncce.learning_graphs_app` | [`cocoindex_flows/curriculum/england/ncce_learning_graphs.py`](british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/education/ncce_learning_graphs.py) |
| `cocoindex_flows.british_isles.scotland.education.*` / `cocoindex_flows.biep_parity.sct_education_embedding` | [`cocoindex_flows/curriculum/scotland.py`](curriculum/scotland.py) |
| `cocoindex_flows.british_isles.wales.education.curriculum_embedding` / `cocoindex_flows.biep_parity.wls_education_embedding` | [`cocoindex_flows/curriculum/wales_curriculum.py`](curriculum/wales_curriculum.py) |
| `cocoindex_flows.british_isles.northern_ireland.education.*` / `cocoindex_flows.biep_parity.ni_education_embedding` | [`cocoindex_flows/curriculum/northern_ireland_curriculum.py`](british_isles/united_kingdom_of_great_britain_and_northern_ireland/northern_ireland/__init__.py) |
| `cocoindex_flows.british_isles.{isle_of_man,jersey,guernsey}.education.*` / `cocoindex_flows.biep_parity.{isle_of_man,jersey,guernsey}_education_embedding` | [`cocoindex_flows/curriculum/crown_dependencies_curriculum.py`](curriculum/crown_dependencies_curriculum.py) |
| `cocoindex_flows.british_isles.university.app_factory` | [`cocoindex_flows/curriculum/tertiary/bi_universities.py`](british_isles/bi_universities.py) |
| `cocoindex_flows.education.tertiary.uog.{courses,modules}` | [`cocoindex_flows/curriculum/tertiary/`](curriculum/tertiary/__init__.py) |
| `cocoindex_flows.corpus.{university_embedding,uog_exam_embedding}` | [`cocoindex_flows/curriculum/tertiary/`](curriculum/tertiary/__init__.py) |
| `cocoindex_flows.british_isles.republic_of_ireland.education.university.*` | [`cocoindex_flows/curriculum/tertiary/`](curriculum/tertiary/__init__.py) |
| `cocoindex_flows.british_isles.republic_of_ireland.{ireland_legal_embedding,ie_law_*}` | [`cocoindex_flows/curriculum/law_ie/`](british_isles/republic_of_ireland/law/ireland_legal.py) |
| `cocoindex_flows.subjects.{cross_subject_competency,education_subject}_embedding` / `cocoindex_flows.media.curriculum_hydration` | [`cocoindex_flows/curriculum/cross_subject.py`](curriculum/cross_subject.py) |
| `cocoindex_flows.corpus.government_circulars_embedding` | [`cocoindex_flows/curriculum/government_circulars.py`](curriculum/government_circulars.py) |
| `cocoindex_flows.media.ocr_aware_flow` | [`cocoindex_flows/curriculum/ocr_syllabus.py`](curriculum/ocr_syllabus.py) |

## 5. Corpus & Knowledge Graph Clean Snake-Case Renames

| Legacy Import Path (Shim Retained) | Canonical Module Path |
|:--|:--|
| `cocoindex_flows.corpus.ducklake_extracted_indexer` | [`cocoindex_flows/corpus/ducklake_extracted.py`](local/ducklake_extracted.py) |
| `cocoindex_flows.corpus.deep_research_flow` | [`cocoindex_flows/corpus/deep_research.py`](local/deep_research.py) |
| `cocoindex_flows.corpus.leabharlann_flow` | [`cocoindex_flows/corpus/leabharlann_corpora.py`](local/leabharlann_corpora.py) |
| `cocoindex_flows.corpus.leabharlann_embedding` | [`cocoindex_flows/corpus/leabharlann_archives.py`](local/leabharlann_archives.py) |
| `cocoindex_flows.corpus.local_documents_embedding` | [`cocoindex_flows/corpus/local_documents.py`](local/local_documents.py) |
| `cocoindex_flows.corpus.root_pdfs_embedding` | [`cocoindex_flows/corpus/root_pdfs.py`](local/root_pdfs.py) |
| `cocoindex_flows.corpus.unified_embedding` | [`cocoindex_flows/corpus/unified_code.py`](local/unified_code.py) |
| `cocoindex_flows.knowledge_graph.youtube_kg_embedding` | [`cocoindex_flows/knowledge_graph/youtube_kg.py`](youtube_kg.py) |
