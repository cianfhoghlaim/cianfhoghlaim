/**
 * Entire British Isles Education Router (`/api/curriculum/british-isles/*`).
 *
 * Covers all 8 British Isles subnations (IE, NIR, ENG, SCT, WLS, IMN, JEY, GGY)
 * backed by `british_isles_corpus_manifest.duckdb` (5,194 PDFs), Phase 4 NCCE
 * learning-graph equivalencies (48 cross-walks), and cross-jurisdiction grading
 * / qualification comparisons.
 */
import { existsSync } from "node:fs";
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
    hydrated_pdfs: 5006,
    highlight: "19,167 ROI corpus files, Phase 1 Study Plans, Phase 6 Dialect Oral Player, Phase 7 7-Stage NCCA Certificates & iPad Bilingual Exam Studio",
  },
  {
    code: "NIR",
    name: "Northern Ireland",
    authorities: "CCEA · DENI · Education Authority (EA)",
    stages: ["Foundation / KS1–2", "Key Stage 3", "CCEA GCSE", "CCEA GCE AS / A-Level"],
    flagship_qualifications: "CCEA GCSE (A*–G) · GCE A-Level (A*–E · UCAS Tariff)",
    vernacular_medium: "English + Irish-Medium Education (IME) + Ulster-Scots heritage",
    hydrated_pdfs: 56,
    highlight: "26 direct NI↔ROI syllabus equivalency pairs + live CCEA English Language/Literature deep dive",
  },
  {
    code: "ENG",
    name: "England",
    authorities: "DfE · Ofqual · NCCE · Oak · AQA / OCR / Pearson Edexcel",
    stages: ["EYFS", "KS1–KS2 Primary", "KS3", "KS4 GCSE (9–1)", "KS5 A-Level & T-Levels"],
    flagship_qualifications: "Ofqual GCSE (9–1) · GCE A-Level (A*–E) · T-Levels",
    vernacular_medium: "English + Kernewek (Cornwall heritage elective)",
    hydrated_pdfs: 125,
    highlight: "Phase 4: 5 NCCE PDFs, 6 per-subject learning-graph Pydantic v2 extractors & 48 cell-level NCCE↔NCCA equivalencies",
  },
  {
    code: "SCT",
    name: "Scotland",
    authorities: "Education Scotland · SQA (Qualifications Scotland)",
    stages: ["CfE Early–Fourth Level (BGE)", "National 4 / National 5", "SQA Higher", "SQA Advanced Higher"],
    flagship_qualifications: "National 5 (A–D) · Higher (A–D) · Advanced Higher (A–D)",
    vernacular_medium: "English + Gaelic-Medium Education (GME · Gàidhlig) + Scots",
    hydrated_pdfs: 3,
    highlight: "4-year Scottish Honours entry crosswalk mapping SQA Highers & Advanced Highers to LC H1–H4 and GCE A-Levels",
  },
  {
    code: "WLS",
    name: "Wales",
    authorities: "Curriculum for Wales (6 AoLEs) · Qualifications Wales · WJEC",
    stages: ["Progression Steps 1–3", "Progression Step 4", "Made-for-Wales GCSE", "WJEC AS / A-Level"],
    flagship_qualifications: "WJEC GCSE (A*–G) · WJEC A-Level · Welsh Baccalaureate",
    vernacular_medium: "Statutory Bilingual Cymraeg & English continuum",
    hydrated_pdfs: 4,
    highlight: "6 Areas of Learning & Experience (AoLEs) mapped to NCCA Key Competencies & CCEA Skills",
  },
  {
    code: "IMN",
    name: "Isle of Man",
    authorities: "Dept. of Education, Sport & Culture (DESC)",
    stages: ["Manx 6Es Foundation/Primary", "KS3", "GCSE / IGCSE", "A-Level / UCM"],
    flagship_qualifications: "Cambridge IGCSE / UK GCSE · GCE A-Level",
    vernacular_medium: "English + Bunscoill Ghaelgagh (Manx Gaelic immersion)",
    hydrated_pdfs: 0,
    highlight: "Convex `isle_of_man.ts` jurisdiction schema + hybrid UK/IGCSE & Manx Gaelic immersion pathway",
  },
  {
    code: "JEY",
    name: "Jersey",
    authorities: "Children, Young People, Education & Skills (CYPES)",
    stages: ["EYFS", "Jersey Curriculum KS1–3", "GCSE (9–1)", "A-Level / Highlands College"],
    flagship_qualifications: "Ofqual GCSE (9–1) · GCE A-Level · BTEC",
    vernacular_medium: "English + L'Office du Jèrriais heritage track",
    hydrated_pdfs: 0,
    highlight: "Jersey statutory adaptation of England KS1–4 with Channel Islands civic & Jèrriais modules",
  },
  {
    code: "GGY",
    name: "Guernsey",
    authorities: "States of Guernsey Committee for Education, Sport & Culture",
    stages: ["Bailiwick Curriculum Early–KS3", "GCSE (9–1)", "A-Level / IB Diploma"],
    flagship_qualifications: "GCSE (9–1) · GCE A-Level · International Baccalaureate (IB)",
    vernacular_medium: "English + Guernésiais heritage option",
    hydrated_pdfs: 0,
    highlight: "Dual GCE A-Level & IB Diploma upper-secondary crosswalk into UK & Irish HE",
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

export const britishIslesEducationRouter = new Hono()
  .get("/overview", (c) => {
    const totalPdfs = BRITISH_ISLES_SUBNATIONS.reduce((acc, s) => acc + s.hydrated_pdfs, 0);
    const hasManifest =
      existsSync(resolve("/srv/stedding/lakehouse/british_isles_corpus_manifest.duckdb")) ||
      existsSync(resolve(process.cwd(), "../../stedding/lakehouse/british_isles_corpus_manifest.duckdb"));
    return c.json({
      ok: true,
      scope: "entire_british_isles",
      subnation_count: BRITISH_ISLES_SUBNATIONS.length,
      total_hydrated_pdfs: totalPdfs,
      ncce_equivalency_pairs: 48,
      ni_roi_equivalency_pairs: 26,
      manifest_duckdb_present: hasManifest,
      subnations: BRITISH_ISLES_SUBNATIONS,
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
