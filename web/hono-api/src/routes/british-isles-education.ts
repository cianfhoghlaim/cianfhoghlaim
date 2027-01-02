/**
 * Entire British Isles Education Router (`/api/curriculum/british-isles/*`).
 *
 * Covers all 8 British Isles subnations (IE, NIR, ENG, SCT, WLS, IMN, JEY, GGY)
 * backed by `british_isles_corpus_manifest.duckdb` (5,615 PDFs), converged
 * `education_curricula_public.duckdb` (208 Markdown sidecars, 87 Pydantic v2
 * syllabus extractions via local Metal Gemma 4 E4B `:8888`), 2,494 768-d
 * `google/embeddinggemma-2` LanceDB vectors, and cross-jurisdiction grading /
 * qualification comparisons.
 */
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { Hono } from "hono";

export interface BritishIslesSubnation {
  code: "IE" | "NIR" | "ENG" | "SCT" | "WLS" | "IMN" | "JEY" | "GGY";
  name: string;
  authorities: string;
  stages: string[];
  flagship_qualifications: string;
  vernacular_medium: string;
  hydrated_pdfs: number;
  curriculum_pdfs?: number;
  extracted_markdown_docs?: number;
  structured_specs_count?: number;
  indexed_chunks_count?: number;
  highlight: string;
}

export const BRITISH_ISLES_SUBNATIONS: BritishIslesSubnation[] = [
  {
    code: "IE",
    name: "Republic of Ireland",
    authorities: "NCCA · SEC · Dept. of Education · Oide · QQI",
    stages: ["Aistear (Early Years)", "Primary (Junior–6th)", "Junior Cycle (JC)", "Transition Year (TY)", "Leaving Certificate (LC)", "QQI / Higher Ed"],
    flagship_qualifications: "Junior Cycle · Leaving Cert (H1–H8 / O1–O8 · CAO Points)",
    vernacular_medium: "Gaeilge (Gaelscoileanna & Gaeltacht) + English",
    hydrated_pdfs: 5330,
    curriculum_pdfs: 5330,
    extracted_markdown_docs: 70,
    structured_specs_count: 11,
    indexed_chunks_count: 709,
    highlight: "5,330 official NCCA/SEC PDFs (70 Markdown sidecars, 11 Pydantic v2 LCSyllabus specs, 709 768-d LanceDB chunks), Phase 1 Study Plans, Phase 6 Dialect Oral Player & iPad Bilingual Exam Studio",
  },
  {
    code: "NIR",
    name: "Northern Ireland",
    authorities: "CCEA · DENI · Education Authority (EA)",
    stages: ["Foundation / KS1–2", "Key Stage 3", "CCEA GCSE", "CCEA GCE AS / A-Level"],
    flagship_qualifications: "CCEA GCSE (A*–G) · GCE A-Level (A*–E · UCAS Tariff)",
    vernacular_medium: "English + Irish-Medium Education (IME) + Ulster-Scots heritage",
    hydrated_pdfs: 95,
    curriculum_pdfs: 95,
    extracted_markdown_docs: 83,
    structured_specs_count: 20,
    indexed_chunks_count: 703,
    highlight: "95 official CCEA/DENI PDFs hydrated (83 Markdown sidecars, 20 Pydantic v2 NISubjectSpec extractions, 703 768-d LanceDB chunks) + dedicated CocoIndex 1.4 NI flows & 26 NI↔ROI parity pairs",
  },
  {
    code: "ENG",
    name: "England",
    authorities: "DfE · Ofqual · NCCE · Oak · AQA / OCR / Pearson Edexcel",
    stages: ["EYFS", "KS1–KS2 Primary", "KS3", "KS4 GCSE (9–1)", "KS5 A-Level & T-Levels"],
    flagship_qualifications: "Ofqual GCSE (9–1) · GCE A-Level (A*–E) · T-Levels",
    vernacular_medium: "English + Kernewek (Cornwall heritage elective)",
    hydrated_pdfs: 174,
    curriculum_pdfs: 174,
    extracted_markdown_docs: 39,
    structured_specs_count: 20,
    indexed_chunks_count: 759,
    highlight: "174 official DfE/Ofqual/AQA/OCR PDFs (39 Markdown sidecars, 20 Pydantic v2 ENSubjectSpec extractions, 759 768-d LanceDB chunks) + 48 NCCE↔NCCA parity pairs",
  },
  {
    code: "SCT",
    name: "Scotland",
    authorities: "Education Scotland · SQA (Qualifications Scotland)",
    stages: ["CfE Early–Fourth Level (BGE)", "National 4 / National 5", "SQA Higher", "SQA Advanced Higher"],
    flagship_qualifications: "National 5 (A–D) · Higher (A–D) · Advanced Higher (A–D)",
    vernacular_medium: "English + Gaelic-Medium Education (GME · Gàidhlig) + Scots",
    hydrated_pdfs: 12,
    curriculum_pdfs: 12,
    extracted_markdown_docs: 12,
    structured_specs_count: 9,
    indexed_chunks_count: 235,
    highlight: "12 official SQA/CfE PDFs (12 Markdown sidecars, 9 SCSubjectSpec extractions, 235 768-d LanceDB chunks) + 4-year Scottish Honours entry crosswalk",
  },
  {
    code: "WLS",
    name: "Wales",
    authorities: "Curriculum for Wales (6 AoLEs) · Qualifications Wales · WJEC",
    stages: ["Progression Steps 1–3", "Progression Step 4", "Made-for-Wales GCSE", "WJEC AS / A-Level"],
    flagship_qualifications: "WJEC GCSE (A*–G) · WJEC A-Level · Welsh Baccalaureate",
    vernacular_medium: "Statutory Bilingual Cymraeg & English continuum",
    hydrated_pdfs: 4,
    curriculum_pdfs: 4,
    extracted_markdown_docs: 4,
    structured_specs_count: 9,
    indexed_chunks_count: 88,
    highlight: "4 official WJEC/Curriculum for Wales PDFs (4 Markdown sidecars, 9 WLSubjectSpec extractions, 88 768-d LanceDB chunks) + 6 AoLE competency crosswalk",
  },
  {
    code: "IMN",
    name: "Isle of Man",
    authorities: "Dept. of Education, Sport & Culture (DESC)",
    stages: ["Manx 6Es Foundation/Primary", "KS3", "GCSE / IGCSE", "A-Level / UCM"],
    flagship_qualifications: "Cambridge IGCSE / UK GCSE · GCE A-Level",
    vernacular_medium: "English + Bunscoill Ghaelgagh (Manx Gaelic immersion)",
    hydrated_pdfs: 0,
    curriculum_pdfs: 0,
    extracted_markdown_docs: 0,
    structured_specs_count: 6,
    indexed_chunks_count: 0,
    highlight: "Convex `isle_of_man.ts` jurisdiction schema + 6 typed baseline specs for hybrid UK/IGCSE & Manx Gaelic immersion pathway",
  },
  {
    code: "JEY",
    name: "Jersey",
    authorities: "Children, Young People, Education & Skills (CYPES)",
    stages: ["EYFS", "Jersey Curriculum KS1–3", "GCSE (9–1)", "A-Level / Highlands College"],
    flagship_qualifications: "Ofqual GCSE (9–1) · GCE A-Level · BTEC",
    vernacular_medium: "English + L'Office du Jèrriais heritage track",
    hydrated_pdfs: 0,
    curriculum_pdfs: 0,
    extracted_markdown_docs: 0,
    structured_specs_count: 6,
    indexed_chunks_count: 0,
    highlight: "Jersey statutory adaptation of England KS1–4 with 6 typed baseline specs & Jèrriais heritage track",
  },
  {
    code: "GGY",
    name: "Guernsey",
    authorities: "States of Guernsey Committee for Education, Sport & Culture",
    stages: ["Bailiwick Curriculum Early–KS3", "GCSE (9–1)", "A-Level / IB Diploma"],
    flagship_qualifications: "GCSE (9–1) · GCE A-Level · International Baccalaureate (IB)",
    vernacular_medium: "English + Guernésiais heritage option",
    hydrated_pdfs: 0,
    curriculum_pdfs: 0,
    extracted_markdown_docs: 0,
    structured_specs_count: 6,
    indexed_chunks_count: 0,
    highlight: "Dual GCE A-Level & IB Diploma upper-secondary crosswalk with 6 typed baseline specs into UK & Irish HE",
  },
];

export const QUALIFICATION_EQUIVALENCY_MATRIX = [
  {
    band: "Top Distinction (EQF 4+ / SCQF 7)",
    roi_lc: "H1 (90–100% · 100 CAO pts)",
    ni_eng_alevel: "GCE A-Level A* (56 UCAS pts)",
    scotland_sqa: "Advanced Higher A (56 UCAS pts)",
    wales_crown: "WJEC A* / Guernsey IB HL 7",
  },
  {
    band: "High Honours (EQF 4)",
    roi_lc: "H2–H3 (70–89% · 77–88 CAO pts)",
    ni_eng_alevel: "GCE A-Level A – B (40–48 UCAS pts)",
    scotland_sqa: "Adv Higher B–C / Higher A (33–48 pts)",
    wales_crown: "WJEC A–B / IB HL 6",
  },
  {
    band: "Standard Honours / Matriculation",
    roi_lc: "H4–H5 (50–69% · 56–66 CAO pts)",
    ni_eng_alevel: "GCE A-Level C – D (24–32 UCAS pts)",
    scotland_sqa: "Higher B – C (24–27 UCAS pts)",
    wales_crown: "WJEC C–D / IB HL 5",
  },
  {
    band: "Age-16 Gateway (EQF 3 / SCQF 5)",
    roi_lc: "Junior Cycle Distinction / Higher Merit",
    ni_eng_alevel: "ENG GCSE 9–7 · NI CCEA GCSE A*–A",
    scotland_sqa: "SQA National 5 A – B",
    wales_crown: "Made-for-Wales GCSE A*–A / IoM IGCSE",
  },
];

export function getBritishIslesSubnations(): BritishIslesSubnation[] {
  const candidates = [
    resolve(process.cwd(), "../../stedding/lakehouse/frozen_lakehouse/cianfhoghlaim_subnation_metrics.json"),
    resolve(process.cwd(), "../stedding/lakehouse/frozen_lakehouse/cianfhoghlaim_subnation_metrics.json"),
    resolve(process.cwd(), "stedding/lakehouse/frozen_lakehouse/cianfhoghlaim_subnation_metrics.json"),
    "/srv/stedding/public_oci_export/frozen_lakehouse/cianfhoghlaim_subnation_metrics.json",
  ];
  for (const p of candidates) {
    if (!existsSync(p)) continue;
    try {
      const parsed = JSON.parse(readFileSync(p, "utf8")) as {
        by_code?: Record<
          string,
          {
            hydrated_pdfs?: number;
            curriculum_pdfs?: number;
            extracted_markdown_docs?: number;
            structured_specs_count?: number;
            indexed_chunks_count?: number;
            highlight?: string;
          }
        >;
      };
      if (!parsed.by_code) continue;
      return BRITISH_ISLES_SUBNATIONS.map((sub) => {
        const live = parsed.by_code?.[sub.code];
        if (!live) return sub;
        return {
          ...sub,
          hydrated_pdfs: typeof live.hydrated_pdfs === "number" ? live.hydrated_pdfs : sub.hydrated_pdfs,
          curriculum_pdfs: live.curriculum_pdfs,
          extracted_markdown_docs: live.extracted_markdown_docs,
          structured_specs_count: live.structured_specs_count,
          indexed_chunks_count: live.indexed_chunks_count,
          highlight: live.highlight || sub.highlight,
        };
      });
    } catch {
      continue;
    }
  }
  return BRITISH_ISLES_SUBNATIONS;
}

export const britishIslesEducationRouter = new Hono()
  .get("/overview", (c) => {
    const liveSubnations = getBritishIslesSubnations();
    const totalPdfs = liveSubnations.reduce((acc, s) => acc + s.hydrated_pdfs, 0);
    const hasManifest =
      existsSync(resolve("/srv/stedding/lakehouse/british_isles_corpus_manifest.duckdb")) ||
      existsSync(resolve(process.cwd(), "../../stedding/lakehouse/british_isles_corpus_manifest.duckdb"));
    return c.json({
      ok: true,
      scope: "entire_british_isles",
      subnation_count: liveSubnations.length,
      total_hydrated_pdfs: totalPdfs,
      ncce_equivalency_pairs: 48,
      ni_roi_equivalency_pairs: 26,
      manifest_duckdb_present: hasManifest,
      subnations: liveSubnations,
      equivalency_matrix: QUALIFICATION_EQUIVALENCY_MATRIX,
      gemini_decisions_rubric_preview: {
        model: "gemini-decision-1",
        capability: "Single-pass calibrated probability scoring across up to 1,000 closed-set / rubric criteria over multimodal exam & syllabus inputs.",
      },
    });
  })
  .get("/crosswalk", (c) => {
    return c.json({
      ok: true,
      equivalency_matrix: QUALIFICATION_EQUIVALENCY_MATRIX,
      subnations: BRITISH_ISLES_SUBNATIONS.map(({ code, name, authorities, flagship_qualifications }) => ({
        code,
        name,
        authorities,
        flagship_qualifications,
      })),
    });
  });

export default britishIslesEducationRouter;
