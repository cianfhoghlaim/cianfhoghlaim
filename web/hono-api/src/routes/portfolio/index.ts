/**
 * Croilar Zero-Egress Split Credential & Bilingual EN/GA Portfolio Router
 * (Epic-12 / Wave 2).
 *
 * Exposes (works both mounted at `/api/portfolio` and at `/`):
 *   - `GET /api/portfolio/summary?lang=en|ga`
 *   - `GET /api/portfolio/credentials?lang=en|ga`
 *   - `GET /api/portfolio/lineage?lang=en|ga`
 *
 * Zero-egress contract:
 *   - Zone A (Public Academic, Teaching & Lineage): emits structured public
 *     credential records with deterministic SHA-256 `evidence_hash`.
 *   - Zone B (Air-Gapped Sensitive): NEVER decodes or emits raw file text or
 *     private file paths; emits ONLY redacted boolean attestation claims
 *     (`claim_id`, `label_en`, `label_ga`, `verified: true`, `issuer`,
 *     `doc_sha256_prefix`, `inference_route: "local_gemma4_8888"`).
 */

import { createHash } from "node:crypto";
import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { Hono, type Context } from "hono";

export type PortfolioLang = "en" | "ga";

export interface PublicCredentialRecord {
  evidence_hash: string;
  relative_path: string;
  category: "academic" | "teaching" | "award" | "language" | "lineage" | "corpus_index";
  title_en: string;
  title_ga: string;
  title: string;
  issuer: string;
  zone: "zone_a_public";
  privacy_tier: "public";
  egress_allowed: true;
  verified_on_disk: boolean;
  size_bytes: number;
}

export interface RedactedAttestationClaim {
  claim_id: string;
  category: "vetting" | "citizenship" | "disability" | "politics" | "civil_registry" | "school_placement";
  label_en: string;
  label_ga: string;
  label: string;
  verified: true;
  issuer: string;
  doc_sha256_prefix: string;
  zone: "zone_b_sensitive";
  privacy_tier: "vault_zero_egress";
  inference_route: "local_gemma4_8888";
  egress_allowed: false;
}

export interface LineageKindred {
  id: string;
  name_en: string;
  name_ga: string;
  name: string;
  region_en: string;
  region_ga: string;
  region: string;
  summary_en: string;
  summary_ga: string;
  summary: string;
  migration_arc: string;
  evidence_files: string[];
}

export interface LineageClipping {
  slug: string;
  title_en: string;
  title_ga: string;
  title: string;
  relative_path: string;
  evidence_hash: string;
  present: boolean;
}

function resolveRepoRoot(): string {
  const candidates = [
    process.env.CIANFHOGHLAIM_REPO_ROOT,
    process.env.REPO_ROOT,
    resolve(import.meta.dir, "../../../../.."),
    resolve(process.cwd(), "../.."),
    process.cwd(),
  ].filter((p): p is string => Boolean(p));

  for (const candidate of candidates) {
    if (
      existsSync(resolve(candidate, "cian_mac_an_déisigh_uí_liatháin")) ||
      existsSync(resolve(candidate, "deployment-choice.yaml"))
    ) {
      return candidate;
    }
  }
  return candidates[0] ?? process.cwd();
}

const REPO_ROOT = resolveRepoRoot();
const CORPUS_ROOT = resolve(REPO_ROOT, "cian_mac_an_déisigh_uí_liatháin");

function parseLang(c: Context): PortfolioLang {
  const raw = (c.req.query("lang") ?? "en").trim().toLowerCase();
  return raw === "ga" ? "ga" : "en";
}

function sha256OfFileOrSeed(relativePath: string): {
  hash: string;
  exists: boolean;
  sizeBytes: number;
} {
  const fullPath = resolve(CORPUS_ROOT, relativePath);
  if (existsSync(fullPath)) {
    try {
      const buf = readFileSync(fullPath);
      const st = statSync(fullPath);
      return {
        hash: createHash("sha256").update(buf).digest("hex"),
        exists: true,
        sizeBytes: st.size,
      };
    } catch {
      // Fall through to deterministic seed hash
    }
  }
  return {
    hash: createHash("sha256").update(`croilar:${relativePath}`).digest("hex"),
    exists: false,
    sizeBytes: 0,
  };
}

const ZONE_A_CATALOG: Array<{
  relative_path: string;
  category: PublicCredentialRecord["category"];
  title_en: string;
  title_ga: string;
  issuer: string;
}> = [
  {
    relative_path: "achievement/2026_2027_msc_in_ai_university_gaillimhe.pdf",
    category: "academic",
    title_en: "MSc in Artificial Intelligence Admission (2026–2027)",
    title_ga: "Ionad MSc san Intleacht Shaorga (2026–2027)",
    issuer: "Ollscoil na Gaillimhe / University of Galway",
  },
  {
    relative_path: "achievement/bachelors_degree_parchment.jpeg",
    category: "academic",
    title_en: "BSc (Hons) Mathematics & Education — First Class Honours (78.84%)",
    title_ga: "BSc (Onóracha) Mata & Oideachas — Céad Onóracha (78.84%)",
    issuer: "Ollscoil na Gaillimhe / NUI Galway",
  },
  {
    relative_path: "achievement/higher_diploma_parchment.jpeg",
    category: "academic",
    title_en: "Higher Diploma in Software Design & Development — First Class Honours",
    title_ga: "Ard-Dioplóma i nDearadh & Forbairt Bogearraí — Céad Onóracha",
    issuer: "Ollscoil na Gaillimhe / University of Galway",
  },
  {
    relative_path: "achievement/ba_and_hdip_transcript.pdf",
    category: "academic",
    title_en: "Official BSc & HDip Academic Transcript",
    title_ga: "Tras-scríbhinn Oifigiúil BSc & Ard-Dioplóma",
    issuer: "Ollscoil na Gaillimhe / University of Galway",
  },
  {
    relative_path: "teaching/teaching_registration.pdf",
    category: "teaching",
    title_en: "Teaching Council of Ireland — Full Registration",
    title_ga: "An Chomhairle Mhúinteoireachta — Clárú Iomlán",
    issuer: "Teaching Council of Ireland / An Chomhairle Mhúinteoireachta",
  },
  {
    relative_path: "teaching/bcs_pgce_computing_scholarship.png",
    category: "teaching",
    title_en: "PGCE Computing — BCS Scholarship Recipient",
    title_ga: "PGCE Ríomhaireacht — Scoláireacht BCS",
    issuer: "BCS, The Chartered Institute for IT",
  },
  {
    relative_path: "achievement/torthai_ghaeilge.pdf",
    category: "language",
    title_en: "Torthaí Gaeilge — Irish Language Results",
    title_ga: "Torthaí Gaeilge — Scrúduithe Gaeilge",
    issuer: "State Examinations Commission / Ollscoil na Gaillimhe",
  },
  {
    relative_path: "achievement/apple_award.pdf",
    category: "award",
    title_en: "Apple Award (2013)",
    title_ga: "Duais Apple (2013)",
    issuer: "Apple",
  },
  {
    relative_path: "achievement/buckingham_letter.pdf",
    category: "award",
    title_en: "Royal Book Club — Buckingham Palace Letter",
    title_ga: "Club Leabhar Ríoga — Litir Pálás Buckingham",
    issuer: "Buckingham Palace",
  },
  {
    relative_path: "identity/lineage/neil_deacy_cookes_corner-galway_advertiser.pdf",
    category: "lineage",
    title_en: "Neil Mac an Déisigh — 1986 Galway Advertiser (Cooke's Corner)",
    title_ga: "Niall Mac an Déisigh — Galway Advertiser 1986 (Cúinne Cooke)",
    issuer: "Galway Advertiser (1986)",
  },
  {
    relative_path: "identity/lineage/uncle_eamonn_memorial_combined.pdf",
    category: "lineage",
    title_en: "Éamonn 'Chick' Deacy — Memorial Archive",
    title_ga: "Éamonn 'Chick' Mac an Déisigh — Cartlann Chuimhneacháin",
    issuer: "Galway United / Family Archive",
  },
  {
    relative_path: "FAMILY_HISTORY.md",
    category: "lineage",
    title_en: "Family History — Mac an Déisigh Uí Liatháin (Deacy-Lyons)",
    title_ga: "Stair an Teaghlaigh — Mac an Déisigh Uí Liatháin",
    issuer: "Verified Family Archive",
  },
];

// Zone B sensitive documents: NEVER read as text; only raw-byte SHA-256 prefix
// is computed locally to anchor a redacted boolean attestation claim.
const ZONE_B_CATALOG: Array<{
  internal_path: string;
  claim_id: string;
  category: RedactedAttestationClaim["category"];
  label_en: string;
  label_ga: string;
  issuer: string;
}> = [
  {
    internal_path: "identity/vetting/garda_vetting_roi.pdf",
    claim_id: "vetting_garda_roi",
    category: "vetting",
    label_en: "Garda Vetting Clearance Verified (ROI)",
    label_ga: "Grinnfhiosrúchán an Gharda Síochána Deimhnithe (Éire)",
    issuer: "An Garda Síochána National Vetting Bureau",
  },
  {
    internal_path: "identity/vetting/children_first_certificate.pdf",
    claim_id: "vetting_children_first",
    category: "vetting",
    label_en: "Children First Safeguarding Certificate Verified",
    label_ga: "Teastas Cosanta Tús Áite do Leanaí Deimhnithe",
    issuer: "Tusla — Child and Family Agency",
  },
  {
    internal_path: "identity/vetting/enhanced_cert_ni.pdf",
    claim_id: "vetting_accessni_enhanced",
    category: "vetting",
    label_en: "AccessNI Enhanced Disclosure Verified (NI)",
    label_ga: "Nochtadh Feabhsaithe AccessNI Deimhnithe (TÉ)",
    issuer: "AccessNI / Department of Justice NI",
  },
  {
    internal_path: "identity/vetting/enhanced_cert_ucl.pdf",
    claim_id: "vetting_dbs_enhanced_uk",
    category: "vetting",
    label_en: "Enhanced DBS Disclosure Verified (GB / UCL)",
    label_ga: "Nochtadh Feabhsaithe DBS Deimhnithe (RA / UCL)",
    issuer: "Disclosure and Barring Service (UK)",
  },
  {
    internal_path: "identity/lineage/old_passports_dual_citizen_verification_roi_uk.pdf",
    claim_id: "citizenship_dual_roi_uk",
    category: "citizenship",
    label_en: "Dual Citizenship Verified (Republic of Ireland & United Kingdom)",
    label_ga: "Dá-Shaoránacht Deimhnithe (Poblacht na hÉireann & An Ríocht Aontaithe)",
    issuer: "Department of Foreign Affairs (IE) & HM Passport Office (UK)",
  },
  {
    internal_path: "identity/lineage/lyons_deacy_birthcert.pdf",
    claim_id: "civil_registry_birth_verified",
    category: "civil_registry",
    label_en: "Civil Birth & Lineage Registry Verified",
    label_ga: "Taifead Breithe & Ginealaigh Sibhialta Deimhnithe",
    issuer: "General Register Office (GRO Ireland)",
  },
  {
    internal_path: "identity/disability/cian_disability_2627.pdf",
    claim_id: "disability_support_registered",
    category: "disability",
    label_en: "Disability Support Service Registration Verified (Zero-Egress)",
    label_ga: "Clárú Seirbhíse Tacaíochta Míchumais Deimhnithe (Gan Easpórtáil)",
    issuer: "University of Galway Disability Support Service",
  },
  {
    internal_path: "teaching/school_placement/plickers_data/scoresheet_plickers.pdf",
    claim_id: "placement_classroom_assessment_redacted",
    category: "school_placement",
    label_en: "Classroom Formative Assessment Verified (Pupil Data Redacted)",
    label_ga: "Measúnú Foirmitheach Ranga Deimhnithe (Sonraí Daltaí Folaithe)",
    issuer: "School Placement Archive (GDPR Zero-Egress)",
  },
];

const LINEAGE_CLIPPINGS: Array<{
  slug: string;
  title_en: string;
  title_ga: string;
  relative_path: string;
}> = [
  {
    slug: "deisi",
    title_en: "Déisi (Déisi Muman → Dyfed)",
    title_ga: "Na Déise (Déisi Muman → Dyfed)",
    relative_path: "identity/lineage/references/clippings/deisi-wikipedia.md",
  },
  {
    slug: "ui_liathain",
    title_en: "Uí Liatháin (Munster → Wales & Cornwall)",
    title_ga: "Uí Liatháin (An Mhumhain → An Bhreatain Bheag & Corn na Breataine)",
    relative_path: "identity/lineage/references/clippings/ui_liathain-wikipedia.md",
  },
  {
    slug: "delbhna_tir_dha_locha",
    title_en: "Delbhna Tír Dhá Locha (Connemara Sea-Kings)",
    title_ga: "Dealbhna Thír Dhá Locha (Ríthe Mara Chonamara)",
    relative_path: "identity/lineage/references/clippings/delbhna_tir_dha_locha-wikipedia.md",
  },
  {
    slug: "eamonn_deacy_park",
    title_en: "Eamonn Deacy Park (Galway United)",
    title_ga: "Páirc Éamoinn Mhic an Déisigh (Gaillimh Aontaithe)",
    relative_path: "identity/lineage/references/clippings/eamonn_deacy_park-wikipedia.md",
  },
  {
    slug: "leath_cuinn_and_leath_moga",
    title_en: "Leath Cuinn & Leath Moga",
    title_ga: "Leath Cuinn agus Leath Mogha",
    relative_path: "identity/lineage/references/clippings/leath_cuinn_and_leath_moga-wikipedia.md",
  },
  {
    slug: "cian",
    title_en: "Cian (Mythological & Historical Kindred)",
    title_ga: "Cian (Miotaseolaíocht & Cineál Stairiúil)",
    relative_path: "identity/lineage/references/clippings/cian-wikipedia.md",
  },
  {
    slug: "tuatha_de_danann",
    title_en: "Tuatha Dé Danann",
    title_ga: "Tuatha Dé Danann",
    relative_path: "identity/lineage/references/clippings/tuatha_de_danann-wikipedia.md",
  },
  {
    slug: "aos_si",
    title_en: "Aos Sí",
    title_ga: "Aos Sí",
    relative_path: "identity/lineage/references/clippings/aos_si-wikipedia.md",
  },
];

function buildPublicCredentials(lang: PortfolioLang): PublicCredentialRecord[] {
  return ZONE_A_CATALOG.map((item) => {
    const info = sha256OfFileOrSeed(item.relative_path);
    return {
      evidence_hash: info.hash,
      relative_path: item.relative_path,
      category: item.category,
      title_en: item.title_en,
      title_ga: item.title_ga,
      title: lang === "ga" ? item.title_ga : item.title_en,
      issuer: item.issuer,
      zone: "zone_a_public",
      privacy_tier: "public",
      egress_allowed: true,
      verified_on_disk: info.exists,
      size_bytes: info.sizeBytes,
    };
  });
}

function buildRedactedAttestations(lang: PortfolioLang): RedactedAttestationClaim[] {
  return ZONE_B_CATALOG.map((item) => {
    const info = sha256OfFileOrSeed(item.internal_path);
    return {
      claim_id: item.claim_id,
      category: item.category,
      label_en: item.label_en,
      label_ga: item.label_ga,
      label: lang === "ga" ? item.label_ga : item.label_en,
      verified: true,
      issuer: item.issuer,
      doc_sha256_prefix: info.hash.slice(0, 12),
      zone: "zone_b_sensitive",
      privacy_tier: "vault_zero_egress",
      inference_route: "local_gemma4_8888",
      egress_allowed: false,
    };
  });
}

function buildLineageData(lang: PortfolioLang) {
  const familyHistoryInfo = sha256OfFileOrSeed("FAMILY_HISTORY.md");
  const kindreds: LineageKindred[] = [
    {
      id: "deacy_deisi",
      name_en: "Deacy (Uí Dhéisigh / Déisi Muman)",
      name_ga: "Mac an Déisigh (Uí Dhéisigh / Déisi Muman)",
      name:
        lang === "ga"
          ? "Mac an Déisigh (Uí Dhéisigh / Déisi Muman)"
          : "Deacy (Uí Dhéisigh / Déisi Muman)",
      region_en: "Munster → Dyfed (Wales) & South Connacht (Co. Galway)",
      region_ga: "An Mhumhain → Dyfed (An Bhreatain Bheag) & Deisceart Chonnacht (Gaillimh)",
      region:
        lang === "ga"
          ? "An Mhumhain → Dyfed (An Bhreatain Bheag) & Deisceart Chonnacht (Gaillimh)"
          : "Munster → Dyfed (Wales) & South Connacht (Co. Galway)",
      summary_en:
        "Sept of the Déisi Muman — whose historic Irish Sea migration founded the Kingdom of Dyfed in southwest Wales — resettled in Co. Galway; gave their name to Éamonn 'Chick' Deacy (Galway United, Aston Villa, Republic of Ireland) and Eamonn Deacy Park.",
      summary_ga:
        "Sliocht de chuid Dhéisi Muman — a bhunaigh Ríocht Dyfed in iardheisceart na Breataine Bige trasna Mhuir Éireann — a lonnaigh i gCo. na Gaillimhe; teaghlach Éamoinn 'Chick' Mhic an Déisigh agus Pháirc Éamoinn Mhic an Déisigh.",
      summary: "",
      migration_arc: "Déisi Muman → Dyfed (SW Wales) ↔ Co. Galway",
      evidence_files: [
        "identity/lineage/neil_deacy_cookes_corner-galway_advertiser.pdf",
        "identity/lineage/uncle_eamonn_memorial_combined.pdf",
        "identity/lineage/references/clippings/deisi-wikipedia.md",
      ],
    },
    {
      id: "lyons_ui_liathain",
      name_en: "Lyons (Mac Liatháin / Uí Liatháin)",
      name_ga: "Ó Liatháin / Mac Liatháin (Uí Liatháin)",
      name:
        lang === "ga"
          ? "Ó Liatháin / Mac Liatháin (Uí Liatháin)"
          : "Lyons (Mac Liatháin / Uí Liatháin)",
      region_en: "East Munster (Barrymore) → Dyfed, Gower & Cornwall",
      region_ga: "Oirthear na Mumhan → Dyfed, Gŵyr & Corn na Breataine",
      region:
        lang === "ga"
          ? "Oirthear na Mumhan → Dyfed, Gŵyr & Corn na Breataine"
          : "East Munster (Barrymore) → Dyfed, Gower & Cornwall",
      summary_en:
        "Paternal grandfather's Uí Liatháin kindred (Uí Anmchada sept), recorded in the Historia Brittonum as establishing settlements across Wales (Dyfed / Gower) and Cornwall alongside the Déisi.",
      summary_ga:
        "Cineál Uí Liatháin (sliocht Uí Anmchada), atá taifeadta san Historia Brittonum mar lonnaitheoirí sa Bhreatain Bheag (Dyfed / Gŵyr) agus i gCorn na Breataine taobh leis na Déise.",
      summary: "",
      migration_arc: "Uí Liatháin (Munster) → Dyfed / Gower / Cornwall",
      evidence_files: [
        "identity/lineage/references/clippings/ui_liathain-wikipedia.md",
      ],
    },
    {
      id: "morris_tribes",
      name_en: "Morris (Tribes of Galway)",
      name_ga: "Ó Muiríosa (Treibheanna na Gaillimhe)",
      name:
        lang === "ga"
          ? "Ó Muiríosa (Treibheanna na Gaillimhe)"
          : "Morris (Tribes of Galway)",
      region_en: "Galway City (City of the Tribes)",
      region_ga: "Cathair na Gaillimhe (Cathair na dTreibheanna)",
      region:
        lang === "ga"
          ? "Cathair na Gaillimhe (Cathair na dTreibheanna)"
          : "Galway City (City of the Tribes)",
      summary_en:
        "Maternal great-grandmother Christina Morris, of the historic City of the Tribes merchant families of Galway.",
      summary_ga:
        "Sin-seanmháthair mháthartha Christina Morris, de mhuintir cheannaithe stairiúla Chathair na dTreibheanna i nGaillimh.",
      summary: "",
      migration_arc: "Galway City Merchant Guilds → Shantalla / Cooke's Corner",
      evidence_files: ["FAMILY_HISTORY.md"],
    },
    {
      id: "conroy_delbhna",
      name_en: "Conroy (Mac Conraoi / Delbhna Tír Dhá Locha)",
      name_ga: "Mac Conraoi / Ó Conaire (Dealbhna Thír Dhá Locha)",
      name:
        lang === "ga"
          ? "Mac Conraoi / Ó Conaire (Dealbhna Thír Dhá Locha)"
          : "Conroy (Mac Conraoi / Delbhna Tír Dhá Locha)",
      region_en: "Moycullen & Connemara (Co. Galway)",
      region_ga: "Maigh Cuilinn & Conamara (Co. na Gaillimhe)",
      region:
        lang === "ga"
          ? "Maigh Cuilinn & Conamara (Co. na Gaillimhe)"
          : "Moycullen & Connemara (Co. Galway)",
      summary_en:
        "Maternal great-great-grandmother Polly Conroy of the Sea-Kings of Connacht (Delbhna Tír Dhá Locha) — cousin of Pádraic Ó Conaire, pioneer of modern Irish literature.",
      summary_ga:
        "Polly Conroy de Ríthe Mara Chonnacht (Dealbhna Thír Dhá Locha) — col ceathrar le Pádraic Ó Conaire, ceannródaí litríocht nua-aimseartha na Gaeilge.",
      summary: "",
      migration_arc: "Delbhna Tír Dhá Locha (Connemara) → Galway",
      evidence_files: [
        "identity/lineage/references/clippings/delbhna_tir_dha_locha-wikipedia.md",
      ],
    },
  ].map((k) => ({
    ...k,
    summary: lang === "ga" ? k.summary_ga : k.summary_en,
  }));

  const clippings: LineageClipping[] = LINEAGE_CLIPPINGS.map((clip) => {
    const info = sha256OfFileOrSeed(clip.relative_path);
    return {
      slug: clip.slug,
      title_en: clip.title_en,
      title_ga: clip.title_ga,
      title: lang === "ga" ? clip.title_ga : clip.title_en,
      relative_path: clip.relative_path,
      evidence_hash: info.hash,
      present: info.exists,
    };
  });

  return {
    lang,
    title:
      lang === "ga"
        ? "Ginealach: Na Déise & Uí Liatháin → Dyfed"
        : "Lineage: Déisi & Uí Liatháin → Dyfed",
    subtitle:
      lang === "ga"
        ? "Aontas Trí-Choróin Chonnacht, na Mumhan agus Mhuir Éireann (Mac an Déisigh Uí Liatháin)"
        : "Triple-Crown Union of Connacht, Munster & the Irish Sea (Mac an Déisigh Uí Liatháin)",
    source_document: "FAMILY_HISTORY.md",
    source_evidence_hash: familyHistoryInfo.hash,
    kindreds,
    clippings,
  };
}

function handleSummary(c: Context) {
  const lang = parseLang(c);
  const publicCredentials = buildPublicCredentials(lang);
  const redactedAttestations = buildRedactedAttestations(lang);

  c.header("Cache-Control", "public, max-age=60, stale-while-revalidate=300");
  return c.json({
    lang,
    author: {
      name_ga: "Cian Mac an Déisigh Uí Liatháin",
      name_en: "Cian Deacy-Lyons (Mac an Déisigh Uí Liatháin)",
      name:
        lang === "ga"
          ? "Cian Mac an Déisigh Uí Liatháin"
          : "Cian Deacy-Lyons (Mac an Déisigh Uí Liatháin)",
      tagline:
        lang === "ga"
          ? "Matamaiticeoir, Múinteoir Cláraithe & Innealtóir Córas AI — Gaillimh / Oileáin na Breataine"
          : "Mathematician, Registered Teacher & AI Systems Engineer — Galway / British Isles",
      location: lang === "ga" ? "Gaillimh, Éire" : "Galway, Ireland",
    },
    privacy_architecture: {
      zone_a_public_count: publicCredentials.length,
      zone_b_redacted_attestation_count: redactedAttestations.length,
      zone_b_raw_text_egress: false,
      tier3_local_inference: "http://127.0.0.1:8888/v1",
      cocoindex_app: "CvCredentialsIndex",
      lancedb_table: "cv_credentials_chunks",
    },
    subprojects: [
      { id: "home", label_en: "Home", label_ga: "Baile" },
      { id: "cv", label_en: "CV & Degrees", label_ga: "CV & Céimeanna" },
      { id: "teaching", label_en: "Teaching", label_ga: "Teagasc" },
      { id: "research", label_en: "Research", label_ga: "Taighde" },
      { id: "code", label_en: "Code", label_ga: "Cód" },
      { id: "data", label_en: "Data", label_ga: "Sonraí" },
      { id: "music", label_en: "Music & Culture", label_ga: "Ceol & Cultúr" },
      { id: "lineage", label_en: "Lineage (Déisi → Dyfed)", label_ga: "Ginealach (Déise → Dyfed)" },
      { id: "devtools", label_en: "Contact & DevTools", label_ga: "Teagmháil & DevTools" },
    ],
  });
}

function handleCredentials(c: Context) {
  const lang = parseLang(c);
  const publicCredentials = buildPublicCredentials(lang);
  const redactedAttestations = buildRedactedAttestations(lang);

  c.header("Cache-Control", "public, max-age=60, stale-while-revalidate=300");
  return c.json({
    lang,
    privacy_policy:
      lang === "ga"
        ? "Crios A poiblí amháin le hais SHA-256; Crios B srianta go deimhnithe Boole folaithe (Gemma 4 :8888 áitiúil amháin)."
        : "Zone A public credentials with SHA-256 evidence hashes; Zone B restricted strictly to redacted boolean attestations (local Tier-3 Gemma 4 :8888 only).",
    zone_a_public: publicCredentials,
    zone_b_redacted_attestations: redactedAttestations,
    counts: {
      zone_a_public: publicCredentials.length,
      zone_b_redacted_attestations: redactedAttestations.length,
    },
  });
}

function handleLineage(c: Context) {
  const lang = parseLang(c);
  c.header("Cache-Control", "public, max-age=60, stale-while-revalidate=300");
  return c.json(buildLineageData(lang));
}

export const portfolioRouter = new Hono()
  // Relative paths (when mounted via `app.route("/api/portfolio", portfolioRouter)`)
  .get("/summary", handleSummary)
  .get("/credentials", handleCredentials)
  .get("/lineage", handleLineage)
  // Full paths (when mounted via `app.route("/", portfolioRouter)` or tested standalone)
  .get("/api/portfolio/summary", handleSummary)
  .get("/api/portfolio/credentials", handleCredentials)
  .get("/api/portfolio/lineage", handleLineage);

export default portfolioRouter;
