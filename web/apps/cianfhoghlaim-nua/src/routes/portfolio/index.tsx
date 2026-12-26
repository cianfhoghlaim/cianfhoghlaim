/**
 * Croilar Bilingual (EN ⇄ GA) 9-Subproject Portfolio & `/devtools` Hub
 * (Epic-12 / Wave 2).
 *
 * Subprojects:
 *   1. Baile / Home
 *   2. CV & Céimeanna / CV & Degrees
 *   3. Teagasc / Teaching
 *   4. Taighde / Research
 *   5. Cód / Code
 *   6. Sonraí / Data
 *   7. Ceol & Cultúr / Music & Culture
 *   8. Ginealach / Lineage (Déisi & Uí Liatháin → Dyfed)
 *   9. Teagmháil & DevTools / Contact & DevTools
 */

import { useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../../copilot/agui-bridge";
import { LineageStrip } from "../../components/lineage";

export const Route = createFileRoute("/portfolio/" as never)({
  component: CroilarPortfolioHubPage,
});

type Lang = "en" | "ga";
type SubprojectId =
  | "home"
  | "cv"
  | "teaching"
  | "research"
  | "code"
  | "data"
  | "music"
  | "lineage"
  | "devtools";

interface PublicCredential {
  evidence_hash: string;
  relative_path: string;
  category: string;
  title_en: string;
  title_ga: string;
  title: string;
  issuer: string;
  zone: "zone_a_public";
  privacy_tier: "public";
  verified_on_disk: boolean;
}

interface RedactedAttestation {
  claim_id: string;
  category: string;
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

interface CredentialsResponse {
  lang: Lang;
  privacy_policy: string;
  zone_a_public: PublicCredential[];
  zone_b_redacted_attestations: RedactedAttestation[];
  counts: {
    zone_a_public: number;
    zone_b_redacted_attestations: number;
  };
}

interface LineageKindred {
  id: string;
  name: string;
  region: string;
  summary: string;
  migration_arc: string;
  evidence_files: string[];
}

interface LineageClipping {
  slug: string;
  title: string;
  relative_path: string;
  evidence_hash: string;
  present: boolean;
}

interface LineageResponse {
  lang: Lang;
  title: string;
  subtitle: string;
  source_document: string;
  source_evidence_hash: string;
  kindreds: LineageKindred[];
  clippings: LineageClipping[];
}

interface SummaryResponse {
  lang: Lang;
  author: {
    name: string;
    tagline: string;
    location: string;
  };
  privacy_architecture: {
    zone_a_public_count: number;
    zone_b_redacted_attestation_count: number;
    zone_b_raw_text_egress: false;
    tier3_local_inference: string;
    cocoindex_app: string;
    lancedb_table: string;
  };
}

const SUBPROJECTS: ReadonlyArray<{
  id: SubprojectId;
  label_en: string;
  label_ga: string;
  badge: string;
}> = [
  { id: "home", label_en: "Home", label_ga: "Baile", badge: "01" },
  { id: "cv", label_en: "CV & Degrees", label_ga: "CV & Céimeanna", badge: "02" },
  { id: "teaching", label_en: "Teaching", label_ga: "Teagasc", badge: "03" },
  { id: "research", label_en: "Research", label_ga: "Taighde", badge: "04" },
  { id: "code", label_en: "Code", label_ga: "Cód", badge: "05" },
  { id: "data", label_en: "Data", label_ga: "Sonraí", badge: "06" },
  { id: "music", label_en: "Music & Culture", label_ga: "Ceol & Cultúr", badge: "07" },
  { id: "lineage", label_en: "Lineage", label_ga: "Ginealach", badge: "08" },
  { id: "devtools", label_en: "Contact & DevTools", label_ga: "Teagmháil & DevTools", badge: "09" },
];

const DEVTOOLS_SURFACES = [
  {
    name: "Local Gemma 4 (Tier-3 Zero-Egress)",
    url: "http://127.0.0.1:8888/v1",
    role_en: "Air-gapped Zone-B inference & vault attestation",
    role_ga: "Intleacht áitiúil Crios B gan easpórtáil sonraí",
    tier: "Tier-3 Local",
  },
  {
    name: "CocoIndex 1.4 — CvCredentialsIndex",
    url: "/api/portfolio/credentials",
    role_en: "Zone-A vector + FTS index (cv_credentials_chunks)",
    role_ga: "Innéacs veicteoireach + FTS do Chrios A amháin",
    tier: "Lakehouse",
  },
  {
    name: "Paseo Agent Workspace",
    url: "https://paseo.cianfhoghlaim.ie",
    role_en: "Parallel Antigravity ACP agent fleet (:6767)",
    role_ga: "Flít ghníomhairí ACP comhthreomhar (:6767)",
    tier: "Orchestration",
  },
  {
    name: "ADK Web Studio",
    url: "https://adk.cianfhoghlaim.ie",
    role_en: "Google ADK 2.x curriculum & research agents (:8020)",
    role_ga: "Stiúideo gníomhairí curaclaim & taighde ADK (:8020)",
    tier: "Agents",
  },
  {
    name: "Dagster + MotherDuck / DuckLake",
    url: "/admin/control-panel",
    role_en: "BIEP 8-jurisdiction lakehouse & DLT split pipelines",
    role_ga: "Loch sonraí oideachais & píblínte scoite DLT",
    tier: "Data Platform",
  },
  {
    name: "Langfuse + MLflow Observability",
    url: "https://langfuse.cianfhoghlaim.ie",
    role_en: "Zero-PII traces, prompt versions & RAGAS evals",
    role_ga: "Rianta gan PII, leaganacha leid & measúnú RAGAS",
    tier: "Observability",
  },
] as const;

async function fetchJson<T>(path: string, lang: Lang): Promise<T> {
  const base = getApiBaseUrl();
  const res = await fetch(`${base}${path}?lang=${lang}`, {
    credentials: "include",
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} on ${path}`);
  }
  return (await res.json()) as T;
}

export function CroilarPortfolioHubPage(): React.ReactElement {
  const [lang, setLang] = React.useState<Lang>("ga");
  const [activeTab, setActiveTab] = React.useState<SubprojectId>("home");

  const summaryQuery = useQuery({
    queryKey: ["portfolio", "summary", lang],
    queryFn: () => fetchJson<SummaryResponse>("/api/portfolio/summary", lang),
  });

  const credentialsQuery = useQuery({
    queryKey: ["portfolio", "credentials", lang],
    queryFn: () => fetchJson<CredentialsResponse>("/api/portfolio/credentials", lang),
  });

  const lineageQuery = useQuery({
    queryKey: ["portfolio", "lineage", lang],
    queryFn: () => fetchJson<LineageResponse>("/api/portfolio/lineage", lang),
  });

  const t = React.useCallback(
    (en: string, ga: string) => (lang === "ga" ? ga : en),
    [lang],
  );

  const publicCredentials = credentialsQuery.data?.zone_a_public ?? [];
  const redactedAttestations =
    credentialsQuery.data?.zone_b_redacted_attestations ?? [];
  const lineage = lineageQuery.data;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      {/* Header + Bilingual EN ⇄ GA Toggle */}
      <header className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-teal-700">
            {t(
              "Croilar · Zero-Egress Split Credential Portfolio",
              "Croílár · Punann Cáilíochtaí Scoite gan Easpórtáil",
            )}
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">
            {summaryQuery.data?.author.name ??
              t(
                "Cian Deacy-Lyons (Mac an Déisigh Uí Liatháin)",
                "Cian Mac an Déisigh Uí Liatháin",
              )}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {summaryQuery.data?.author.tagline ??
              t(
                "Mathematician, Registered Teacher & AI Systems Engineer — Galway / British Isles",
                "Matamaiticeoir, Múinteoir Cláraithe & Innealtóir Córas AI — Gaillimh / Oileáin na Breataine",
              )}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">
            {t("Zone B: Local Gemma 4 :8888", "Crios B: Gemma 4 Áitiúil :8888")}
          </span>
          <button
            type="button"
            onClick={() => setLang((prev) => (prev === "en" ? "ga" : "en"))}
            aria-label={t("Switch language to Irish", "Athraigh an teanga go Béarla")}
            className="rounded-lg border border-slate-300 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-700"
          >
            {lang === "ga" ? "GA ⇄ EN" : "EN ⇄ GA"}
          </button>
        </div>
      </header>
      <p className="cf-muted text-xs">Showcase: how the public portfolio is assembled from repo sources and published to the edge.</p>
      <LineageStrip routeId="portfolio" />

      {/* 9-Subproject Navigation Rail */}
      <nav
        aria-label={t("Portfolio subprojects", "Fo-thionscadail na punainne")}
        className="flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-2 shadow-sm"
      >
        {SUBPROJECTS.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setActiveTab(item.id)}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                isActive
                  ? "bg-teal-700 text-white shadow-sm"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <span className="font-mono text-[10px] opacity-70">{item.badge}</span>
              <span>{lang === "ga" ? item.label_ga : item.label_en}</span>
            </button>
          );
        })}
      </nav>

      {/* Active Subproject Panel */}
      <main className="space-y-6">
        {activeTab === "home" && (
          <section className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">
                {t("Zone A — Public Credentials", "Crios A — Cáilíochtaí Poiblí")}
              </h2>
              <p className="mt-2 text-3xl font-bold text-teal-700">
                {summaryQuery.data?.privacy_architecture.zone_a_public_count ??
                  publicCredentials.length}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {t(
                  "SHA-256 anchored academic, teaching & lineage records indexed in CocoIndex 1.4.",
                  "Taifid acadúla, teagaisc & ginealaigh le hais SHA-256 innéacsaithe i CocoIndex 1.4.",
                )}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">
                {t("Zone B — Redacted Attestations", "Crios B — Deimhnithe Folaithe")}
              </h2>
              <p className="mt-2 text-3xl font-bold text-amber-700">
                {summaryQuery.data?.privacy_architecture
                  .zone_b_redacted_attestation_count ??
                  redactedAttestations.length}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {t(
                  "Zero raw text egress. Boolean claims only; air-gapped Tier-3 Gemma 4 (:8888).",
                  "Gan aon téacs amh a easpórtáil. Éilimh Bhoole amháin; Gemma 4 áitiúil (:8888).",
                )}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">
                {t("Déisi & Uí Liatháin → Dyfed", "Na Déise & Uí Liatháin → Dyfed")}
              </h2>
              <p className="mt-2 text-3xl font-bold text-indigo-700">
                {lineage?.kindreds.length ?? 4}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {t(
                  "Kindreds documented in FAMILY_HISTORY.md with 8 Wikipedia dual-write clippings.",
                  "Ceithre chineál in FAMILY_HISTORY.md le 8 sleachta tagartha Wikipedia.",
                )}
              </p>
            </div>
          </section>
        )}

        {(activeTab === "cv" || activeTab === "teaching") && (
          <section className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-semibold text-slate-900">
                  {activeTab === "teaching"
                    ? t(
                        "Teaching Registration, PGCE & Safeguarding Attestations",
                        "Clárú Múinteoireachta, PGCE & Deimhnithe Cosanta",
                      )
                    : t(
                        "Zone A — Verified Public Credentials (SHA-256 Anchored)",
                        "Crios A — Cáilíochtaí Poiblí Fíoraithe (Ancaire SHA-256)",
                      )}
                </h2>
                <span className="rounded bg-teal-50 px-2.5 py-1 font-mono text-xs text-teal-800">
                  zone_a_public
                </span>
              </div>

              <div className="mt-4 grid gap-3 md:grid-cols-2">
                {publicCredentials
                  .filter((cred) =>
                    activeTab === "teaching"
                      ? cred.category === "teaching" || cred.category === "academic"
                      : true,
                  )
                  .map((cred) => (
                    <article
                      key={cred.evidence_hash}
                      className="rounded-lg border border-slate-200 bg-slate-50 p-4"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="text-sm font-semibold text-slate-900">
                          {cred.title}
                        </h3>
                        <span className="shrink-0 rounded bg-white px-2 py-0.5 font-mono text-[10px] text-slate-600 ring-1 ring-slate-200">
                          {cred.category}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-600">{cred.issuer}</p>
                      <p className="mt-2 truncate font-mono text-[11px] text-teal-800">
                        sha256: {cred.evidence_hash.slice(0, 16)}…
                      </p>
                    </article>
                  ))}
              </div>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-semibold text-slate-900">
                  {t(
                    "Zone B — Redacted Boolean Attestations (Zero-Egress)",
                    "Crios B — Deimhnithe Boole Folaithe (Gan Easpórtáil)",
                  )}
                </h2>
                <span className="rounded bg-amber-100 px-2.5 py-1 font-mono text-xs text-amber-900">
                  vault_zero_egress · local_gemma4_8888
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">
                {credentialsQuery.data?.privacy_policy ??
                  t(
                    "Sensitive vetting, citizenship, disability & classroom records never leave the local Tier-3 Gemma 4 boundary.",
                    "Ní fhágann taifid íogaire grinnfhiosrúcháin, saoránachta, míchumais ná ranga an teorainn áitiúil Gemma 4 riamh.",
                  )}
              </p>

              <div className="mt-4 grid gap-3 md:grid-cols-2">
                {redactedAttestations.map((claim) => (
                  <article
                    key={claim.claim_id}
                    className="rounded-lg border border-amber-200 bg-white p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-900">
                        {claim.label}
                      </span>
                      <span className="shrink-0 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                        {claim.verified ? t("Verified", "Deimhnithe") : "—"}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{claim.issuer}</p>
                    <p className="mt-2 font-mono text-[11px] text-slate-500">
                      claim: {claim.claim_id} · prefix: {claim.doc_sha256_prefix}
                    </p>
                  </article>
                ))}
              </div>
            </div>
          </section>
        )}

        {activeTab === "lineage" && (
          <section className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold text-slate-900">
                {lineage?.title ??
                  t(
                    "Lineage: Déisi & Uí Liatháin → Dyfed",
                    "Ginealach: Na Déise & Uí Liatháin → Dyfed",
                  )}
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                {lineage?.subtitle ??
                  t(
                    "Triple-Crown Union of Connacht, Munster & the Irish Sea",
                    "Aontas Trí-Choróin Chonnacht, na Mumhan agus Mhuir Éireann",
                  )}
              </p>

              <div className="mt-5 grid gap-4 md:grid-cols-2">
                {(lineage?.kindreds ?? []).map((kindred) => (
                  <article
                    key={kindred.id}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-4"
                  >
                    <h3 className="text-sm font-bold text-slate-900">
                      {kindred.name}
                    </h3>
                    <p className="mt-0.5 text-xs font-medium text-indigo-700">
                      {kindred.migration_arc}
                    </p>
                    <p className="mt-2 text-xs leading-relaxed text-slate-700">
                      {kindred.summary}
                    </p>
                  </article>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-semibold text-slate-900">
                {t(
                  "Verified Wikipedia Dual-Write Clippings (Zone A)",
                  "Sleachta Tagartha Wikipedia Fíoraithe (Crios A)",
                )}
              </h3>
              <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {(lineage?.clippings ?? []).map((clip) => (
                  <div
                    key={clip.slug}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-3"
                  >
                    <p className="text-xs font-semibold text-slate-900">
                      {clip.title}
                    </p>
                    <p className="mt-1 truncate font-mono text-[10px] text-slate-500">
                      sha256: {clip.evidence_hash.slice(0, 12)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        {(activeTab === "research" ||
          activeTab === "code" ||
          activeTab === "data" ||
          activeTab === "music") && (
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900">
              {activeTab === "research" &&
                t(
                  "Research — Bilingual AI, Neuro-Symbolic Curriculum & MSc AI",
                  "Taighde — AI Dátheangach, Curaclam Néara-Siombalach & MSc AI",
                )}
              {activeTab === "code" &&
                t(
                  "Code — Cianfhoghlaim Monorepo, Rust/wgpu & TypeScript",
                  "Cód — Aon-Stór Cianfhoghlaim, Rust/wgpu & TypeScript",
                )}
              {activeTab === "data" &&
                t(
                  "Data — DuckLake, LanceDB, CocoIndex 1.4 & BIEP Lakehouse",
                  "Sonraí — DuckLake, LanceDB, CocoIndex 1.4 & Loch Sonraí BIEP",
                )}
              {activeTab === "music" &&
                t(
                  "Music & Culture — Celtic Vernaculars, Galway & Tuatha MMO",
                  "Ceol & Cultúr — Teangacha Ceilteacha, Gaillimh & Tuatha MMO",
                )}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-700">
              {activeTab === "research" &&
                t(
                  "University of Galway MSc in Artificial Intelligence (2026–2027), BSc (Hons) Mathematics & Education (1:1, 78.84%), and British Isles 8-jurisdiction bilingual curriculum extraction.",
                  "MSc san Intleacht Shaorga in Ollscoil na Gaillimhe (2026–2027), BSc (Onóracha) Mata & Oideachas (1:1, 78.84%), agus eastóscadh curaclaim dátheangach thar 8 ndlínse.",
                )}
              {activeTab === "code" &&
                t(
                  "Unified TanStack Start + Hono + Convex + BAML + Dagster + CocoIndex 1.4 architecture with zero-egress split pipelines and 12-agent orchestration.",
                  "Ailtireacht aontaithe TanStack Start + Hono + Convex + BAML + Dagster + CocoIndex 1.4 le píblínte scoite gan easpórtáil agus ceolfhoireann 12 ghníomhaire.",
                )}
              {activeTab === "data" &&
                t(
                  "24 BIEP Leaving Certificate tables in MotherDuck/DuckLake paired with LanceDB vector + FTS indexes and deterministic SHA-256 lineage tracking.",
                  "24 tábla Ardteistiméireachta BIEP i MotherDuck/DuckLake péireáilte le hinnéacsanna veicteoireacha + FTS LanceDB agus rianú ginealaigh SHA-256.",
                )}
              {activeTab === "music" &&
                t(
                  "Grounded in Galway's bilingual heritage, the 1.5× Native Celtic Vernacular Multiplier (ga, gd, cy, gv, kw, br, sco, nrf), and the Tuatha formative assessment MMO.",
                  "Fréamhaithe in oidhreacht dhátheangach na Gaillimhe, Iolraitheoir 1.5× na dTeangacha Ceilteacha Dúchasacha, agus an cluiche measúnaithe foirmitigh Tuatha.",
                )}
            </p>
          </section>
        )}

        {activeTab === "devtools" && (
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">
                  {t(
                    "Contact & /devtools Operator Hub",
                    "Teagmháil & Mol Oibritheora /devtools",
                  )}
                </h2>
                <p className="mt-1 text-xs text-slate-600">
                  {t(
                    "Direct entrypoints to local Tier-3 zero-egress inference, CocoIndex 1.4, Dagster, Paseo & observability.",
                    "Bealaí díreacha chuig intleacht áitiúil Leibhéal 3 gan easpórtáil, CocoIndex 1.4, Dagster, Paseo & breathnóireacht.",
                  )}
                </p>
              </div>
              <span className="rounded bg-slate-100 px-2.5 py-1 font-mono text-xs text-slate-700">
                /devtools
              </span>
            </div>

            <div className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {DEVTOOLS_SURFACES.map((tool) => (
                <a
                  key={tool.name}
                  href={tool.url}
                  target={tool.url.startsWith("http") ? "_blank" : undefined}
                  rel={tool.url.startsWith("http") ? "noreferrer" : undefined}
                  className="block rounded-lg border border-slate-200 bg-slate-50 p-4 transition hover:border-teal-400 hover:bg-white"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">
                      {tool.name}
                    </span>
                    <span className="rounded bg-teal-50 px-2 py-0.5 text-[10px] font-medium text-teal-800">
                      {tool.tier}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">
                    {lang === "ga" ? tool.role_ga : tool.role_en}
                  </p>
                  <p className="mt-2 truncate font-mono text-[11px] text-teal-700">
                    {tool.url}
                  </p>
                </a>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default CroilarPortfolioHubPage;
