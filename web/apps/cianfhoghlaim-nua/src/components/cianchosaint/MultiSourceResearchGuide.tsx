/**
 * Multi-Source Self-Directed Political Research Guide (Zone A · ClearanceScope.PUBLIC).
 *
 * Strictly neutral, offline-first educational component explaining how anyone can
 * inspect a political party or politician's own public words and own images while
 * countering single-feed filter bubbles and recursive radicalisation.
 *
 * Constraints:
 *   - Uses ONLY verified party handles from `dlt_sources/british_isles/fixtures/allowlist_parties.yaml`.
 *   - Keeps executive / civil-service accounts (e.g. `@welshgovernment`) strictly separate from parties.
 *   - Never ranks, scores, grades, or assigns loaded labels to any political party.
 *   - Zero external network requests; zero login/CAPTCHA bypass guidance.
 */
import * as React from "react";

type JurisdictionCode = "EN" | "IE" | "NI";
type PairKind = "related" | "contrasting";

interface VerifiedParty {
  handle: string;
  name: string;
  verifiedAt: string;
  sourceUrl: string;
  roleNote?: string;
}

interface PairedTopicComparison {
  id: string;
  pairKind: PairKind;
  pairLabel: string;
  partyA: string; // handle
  partyB: string; // handle
  sharedTopic: string;
  framingA: string;
  framingB: string;
  verificationSteps: string[];
}

interface JurisdictionProfile {
  code: JurisdictionCode;
  label: string;
  legislature: string;
  electoralSystem: string;
  nextElectionWindow: string;
  neutralContextNote: string;
  parties: VerifiedParty[];
  comparisons: readonly [PairedTopicComparison, ...PairedTopicComparison[]];
}

const JURISDICTIONS: Record<JurisdictionCode, JurisdictionProfile> = {
  EN: {
    code: "EN",
    label: "England (EN · Westminster)",
    legislature: "UK House of Commons",
    electoralSystem: "First-Past-the-Post (FPTP)",
    nextElectionWindow: "Next UK General Election (due by 2029)",
    neutralContextNote:
      "Covers UK-wide Westminster parties registered for England seats. In adjacent devolved nations, keep executive civil-service accounts such as @welshgovernment strictly separate from party accounts like @plaidcymruwales (Wales) or @thesnp (Scotland).",
    parties: [
      {
        handle: "labourparty",
        name: "Labour Party (UK)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://labour.org.uk/contact/",
      },
      {
        handle: "ukconservative",
        name: "Conservative and Unionist Party (UK)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.conservatives.com/contact",
      },
      {
        handle: "libdems",
        name: "Liberal Democrats",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.libdems.org.uk/contact",
      },
      {
        handle: "reformpartyuk",
        name: "Reform UK",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.reformparty.uk/contact",
      },
      {
        handle: "thegreenparty",
        name: "Green Party of England and Wales",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://greenparty.org.uk/contact/",
      },
    ],
    comparisons: [
      {
        id: "en-contrasting-growth",
        pairKind: "contrasting",
        pairLabel: "Contrasting Pair · Economic Growth & Public Spending",
        partyA: "labourparty",
        partyB: "ukconservative",
        sharedTopic: "Fiscal rules, growth & public-service delivery",
        framingA:
          "Sample theme to inspect: how official posts frame public investment, NHS staffing targets, and planning reform alongside fiscal rules.",
        framingB:
          "Sample theme to inspect: how official posts frame tax-level choices, private-sector growth conditions, and spending discipline.",
        verificationSteps: [
          "Check each party's official policy PDF / manifesto page alongside Instagram captions.",
          "Compare observed_at dates to confirm both posts respond to the same fiscal statement.",
          "Record verbatim source_url and attribution_note before running Jaccard term overlap.",
        ],
      },
      {
        id: "en-related-services",
        pairKind: "related",
        pairLabel: "Related Pair · Environment, Energy & Local Services",
        partyA: "libdems",
        partyB: "thegreenparty",
        sharedTopic: "Energy transition, water quality & local infrastructure",
        framingA:
          "Sample theme to inspect: how official posts frame incremental regulatory reform, consumer bills, and local-council delivery.",
        framingB:
          "Sample theme to inspect: how official posts frame accelerated decarbonisation timelines, public ownership models, and biodiversity targets.",
        verificationSteps: [
          "Verify whether captions link back to parliamentary votes or local council motions.",
          "Check channel balance (website vs Instagram vs PUBLIC Deep Research) for each party.",
          "Keep shared terms distinct from framing context when reading side-by-side excerpts.",
        ],
      },
      {
        id: "en-contrasting-border",
        pairKind: "contrasting",
        pairLabel: "Contrasting Pair · Migration, Border Policy & Energy Bills",
        partyA: "reformpartyuk",
        partyB: "labourparty",
        sharedTopic: "Immigration levels, border administration & household energy costs",
        framingA:
          "Sample theme to inspect: how official posts frame net migration caps, domestic energy extraction, and regulatory rollbacks.",
        framingB:
          "Sample theme to inspect: how official posts frame border enforcement resourcing, skills planning, and renewable-energy investment.",
        verificationSteps: [
          "Pair primary Instagram captions with full manifesto text and PUBLIC Deep Research briefings.",
          "Avoid relying solely on short-form clipped reels or secondary commentary.",
          "Confirm both accounts match allowlist_parties.yaml before indexing.",
        ],
      },
    ],
  },
  IE: {
    code: "IE",
    label: "Republic of Ireland (IE · Dáil Éireann)",
    legislature: "Dáil Éireann / Oireachtas",
    electoralSystem: "Proportional Representation – Single Transferable Vote (PR-STV)",
    nextElectionWindow: "Next Irish General Election (due by 2029)",
    neutralContextNote:
      "Under PR-STV, voters frequently compare related and contrasting parties across preference rankings. Sampling multiple parties and all 3 channels helps avoid echo-chamber drift around local and national issues.",
    parties: [
      {
        handle: "fiannafailparty",
        name: "Fianna Fáil",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.fiannafail.ie/contact",
      },
      {
        handle: "finegael",
        name: "Fine Gael",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.finegael.ie/our-party/contact/",
      },
      {
        handle: "sinnfeinireland",
        name: "Sinn Féin (ROI branch)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.sinnfein.ie/contact",
      },
      {
        handle: "labourparty_ie",
        name: "Irish Labour Party",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.labour.ie/contact/",
      },
      {
        handle: "greenpartyie",
        name: "Green Party / Comhaontas Glas",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.greenparty.ie/contact/",
      },
      {
        handle: "socialdemocrats",
        name: "Social Democrats (Ireland)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.socialdemocrats.ie/contact/",
      },
      {
        handle: "independentirelandparty",
        name: "Independent Ireland",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.independentireland.ie/contact",
      },
      {
        handle: "100redress",
        name: "100% Redress",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.100redress.ie/contact",
      },
      {
        handle: "aontu",
        name: "Aontú (all-island)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://aontu.ie/contact/",
      },
      {
        handle: "pbp_solidarity",
        name: "People Before Profit–Solidarity",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.pbp.ie/contact/",
      },
    ],
    comparisons: [
      {
        id: "ie-related-coalition",
        pairKind: "related",
        pairLabel: "Related Pair · Housing Delivery & Exchequer Management",
        partyA: "fiannafailparty",
        partyB: "finegael",
        sharedTopic: "Housing supply targets, infrastructure & budget priorities",
        framingA:
          "Sample theme to inspect: how official posts frame public-private housing schemes, regional development, and home-ownership supports.",
        framingB:
          "Sample theme to inspect: how official posts frame enterprise competitiveness, capital expenditure, and supply-side housing measures.",
        verificationSteps: [
          "Cross-check Instagram infographics against Department/Oireachtas statements cited on official sites.",
          "Inspect Jaccard term overlap to distinguish shared policy vocabulary from unique emphasis.",
          "Log exact observed_at timestamps for pre-budget vs post-budget posts.",
        ],
      },
      {
        id: "ie-contrasting-housing",
        pairKind: "contrasting",
        pairLabel: "Contrasting Pair · Cost of Living & Housing Model",
        partyA: "sinnfeinireland",
        partyB: "finegael",
        sharedTopic: "Renters, affordable-housing delivery & childcare costs",
        framingA:
          "Sample theme to inspect: how official posts frame state-led affordable housing, rent caps, and public childcare funding.",
        framingB:
          "Sample theme to inspect: how official posts frame targeted tax credits, private-sector build capacity, and fiscal buffers.",
        verificationSteps: [
          "Keep ROI (@sinnfeinireland) and NI (@sinnfeinbelfast) branch handles distinct in queries.",
          "Verify every numerical claim via verbatim source_url and attribution_note.",
          "Require all 3 channels (website + Instagram + PUBLIC Deep Research) before comparing.",
        ],
      },
      {
        id: "ie-related-social",
        pairKind: "related",
        pairLabel: "Related Pair · Public Services, Climate & Workers' Rights",
        partyA: "socialdemocrats",
        partyB: "labourparty_ie",
        sharedTopic: "Healthcare capacity, housing equity & transport investment",
        framingA:
          "Sample theme to inspect: how official posts frame universal healthcare timelines, public-land housing, and governance reform.",
        framingB:
          "Sample theme to inspect: how official posts frame collective bargaining, wage floors, and state infrastructure investment.",
        verificationSteps: [
          "Add a contrasting party (e.g. @independentirelandparty or @aontu) in the wider dataset to keep Shannon diversity high.",
          "Inspect shared-term frequency contrast tables alongside original verbatim excerpts.",
        ],
      },
    ],
  },
  NI: {
    code: "NI",
    label: "Northern Ireland (NI · Stormont)",
    legislature: "Northern Ireland Assembly",
    electoralSystem: "Proportional Representation – Single Transferable Vote (PR-STV)",
    nextElectionWindow: "Next NI Assembly Election (2027)",
    neutralContextNote:
      "Under Stormont power-sharing and PR-STV, neutral research compares unionist, nationalist, and other/cross-community parties side by side using the same 3-channel standard and verified handles.",
    parties: [
      {
        handle: "dupofficial",
        name: "Democratic Unionist Party",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://mydup.com/contact",
      },
      {
        handle: "sinnfeinbelfast",
        name: "Sinn Féin (NI branch)",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.sinnfein.ie/contact",
      },
      {
        handle: "allianceparty",
        name: "Alliance Party of Northern Ireland",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.allianceparty.org/contact",
      },
      {
        handle: "sdlp",
        name: "Social Democratic and Labour Party",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.sdlp.ie/contact/",
      },
      {
        handle: "uuponline",
        name: "Ulster Unionist Party",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://uup.org/contact/",
      },
      {
        handle: "tuvni",
        name: "Traditional Unionist Voice",
        verifiedAt: "2026-06-18",
        sourceUrl: "https://www.tuv.org.uk/contact/",
      },
    ],
    comparisons: [
      {
        id: "ni-contrasting-executive",
        pairKind: "contrasting",
        pairLabel: "Contrasting Pair · Executive Funding, Trade & Constitutional Context",
        partyA: "dupofficial",
        partyB: "sinnfeinbelfast",
        sharedTopic: "Public finances, UK-EU/Windsor Framework trade & healthcare waiting lists",
        framingA:
          "Sample theme to inspect: how official posts frame internal UK market access, unionist representation, and fiscal sustainability.",
        framingB:
          "Sample theme to inspect: how official posts frame all-island economic links, public-service funding, and constitutional planning.",
        verificationSteps: [
          "Ensure @sinnfeinbelfast is tagged separately from ROI's @sinnfeinireland.",
          "Compare Instagram graphics against Stormont press releases and PUBLIC Deep Research.",
          "Check source_url, observed_at, and attribution_note for every excerpt.",
        ],
      },
      {
        id: "ni-related-unionist",
        pairKind: "related",
        pairLabel: "Related Pair · Health Reform, Agriculture & Unionist Framing",
        partyA: "uuponline",
        partyB: "tuvni",
        sharedTopic: "Health transformation, rural economy & devolution accountability",
        framingA:
          "Sample theme to inspect: how official posts frame cross-party executive reform, NHS waiting lists, and centrist unionist priorities.",
        framingB:
          "Sample theme to inspect: how official posts frame trade-border scrutiny, institutional reform, and opposition accountability.",
        verificationSteps: [
          "Pair related intra-tradition comparisons with cross-tradition samples in the same report.",
          "Flag single-channel imbalances using Shannon entropy before interpreting term frequencies.",
        ],
      },
      {
        id: "ni-related-services",
        pairKind: "related",
        pairLabel: "Related Pair · Integrated Services, Housing & Reform",
        partyA: "allianceparty",
        partyB: "sdlp",
        sharedTopic: "Cost of living, integrated public services & Executive reform",
        framingA:
          "Sample theme to inspect: how official posts frame non-designated institutional reform, shared education, and environmental policy.",
        framingB:
          "Sample theme to inspect: how official posts frame social housing, water/infrastructure funding, and cross-community partnership.",
        verificationSteps: [
          "Cross-reference official Assembly committee statements with social-media captions.",
          "Inspect shared-term contrast tables without assigning normative scores or labels.",
        ],
      },
    ],
  },
};

const WORKFLOW_SNIPPET = `# 1. Local browser manifest -> offline-first DLT load (no login/CAPTCHA bypass)
uv run python -m dlt_sources.instagram_profile_case_study --manifest stedding/local_ig_manifest.json

# 2. Merge website + Instagram + PUBLIC Deep Research into DuckDB schema "party_evidence"
uv run python -m dlt_sources.british_isles.unified_party_evidence

# 3. Read-only balance & discourse comparison (Shannon entropy, Jaccard overlap, verbatim excerpts)
uv run python -c "
from agents.adk.tools.party_discourse_statistics import (
    compute_source_diversity_metrics,
    compare_party_pair_discourse,
)
print(compute_source_diversity_metrics('stedding/british_isles_politics.duckdb', 'IE'))
print(compare_party_pair_discourse('stedding/british_isles_politics.duckdb', 'fiannafailparty', 'finegael'))
"`;

export function MultiSourceResearchGuide(): React.ReactElement {
  const [jur, setJur] = React.useState<JurisdictionCode>("IE");
  const [selectedPairId, setSelectedPairId] = React.useState<string>(JURISDICTIONS.IE.comparisons[0].id);
  const [channelsChecked, setChannelsChecked] = React.useState({
    website: true,
    instagram: true,
    deepResearch: false,
    pairedContrast: true,
    verbatimCitation: true,
  });

  const profile = JURISDICTIONS[jur];
  const activeComparison: PairedTopicComparison =
    profile.comparisons.find((c) => c.id === selectedPairId) ?? profile.comparisons[0];

  React.useEffect(() => {
    setSelectedPairId(JURISDICTIONS[jur].comparisons[0].id);
  }, [jur]);

  const channelCount =
    Number(channelsChecked.website) +
    Number(channelsChecked.instagram) +
    Number(channelsChecked.deepResearch);
  const meetsBalanceProtocol =
    channelCount >= 3 && channelsChecked.pairedContrast && channelsChecked.verbatimCitation;

  const findParty = (handle: string): VerifiedParty | undefined =>
    profile.parties.find((p) => p.handle === handle);

  const partyA = findParty(activeComparison.partyA);
  const partyB = findParty(activeComparison.partyB);

  return (
    <section
      aria-label="Multi-Source Self-Directed Political Research Guide"
      className="rounded-2xl border border-indigo-200 bg-white p-6 shadow-xs space-y-6"
    >
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
        <div className="max-w-3xl space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900">
              ZONE A · ClearanceScope.PUBLIC
            </span>
            <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900">
              PRIMARY FEATURE · Offline-First &amp; Strictly Neutral
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
              Zero Rankings · Zero Loaded Labels
            </span>
          </div>
          <h3 className="text-xl font-bold text-slate-900">
            Multi-Source Self-Directed Political Research Guide
          </h3>
          <p className="text-xs text-slate-600 leading-relaxed">
            How anyone can inspect a political party or politician&apos;s <strong>own public words and own images</strong>{" "}
            using the offline-first Instagram profile case-study scraper (
            <code>dlt_sources/instagram_profile_case_study.py</code>) combined with official websites and{" "}
            <code>PUBLIC</code> Deep Research—without bypassing logins, CAPTCHAs, or rate limits.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-[11px] text-slate-700 max-w-xs">
          <div className="font-bold text-slate-900">Executive vs Party Separation</div>
          <p className="mt-0.5">
            Civil-service / executive accounts (e.g. <code>@welshgovernment</code>) are tracked separately from
            political party accounts (e.g. <code>@plaidcymruwales</code>, <code>@labourparty</code>).
          </p>
        </div>
      </div>

      {/* 3-Step Architecture Cards */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 text-xs">
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
          <div className="font-mono text-[11px] font-bold text-indigo-700">
            1 · OFFLINE-FIRST CASE-STUDY SCRAPER
          </div>
          <div className="font-bold text-slate-900">Your Own Browser Manifest → Local DuckDB</div>
          <p className="text-slate-600 leading-relaxed">
            Capture public post URLs, captions, and image metadata directly from your own logged-in browser session
            into a local manifest. <code>dlt_sources/instagram_profile_case_study.py</code> loads the manifest into
            local gitignored storage—<strong>never</strong> bypassing logins, CAPTCHAs, or anti-bot gates.
          </p>
          <div className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-[10px] text-slate-700">
            manifest → DLT merge → read-only DuckDB
          </div>
        </div>

        <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-2">
          <div className="font-mono text-[11px] font-bold text-emerald-800">
            2 · ANTI-RECURSIVE-RADICALISATION PROTOCOL
          </div>
          <div className="font-bold text-slate-900">Enforce ≥ 3 Channels + Paired Comparisons</div>
          <p className="text-slate-700 leading-relaxed">
            Single-feed scrolling amplifies algorithmic filter bubbles. Require <strong>3 independent channels</strong>{" "}
            (official website + public Instagram + <code>PUBLIC</code> Deep Research), pair both{" "}
            <strong>related AND contrasting</strong> parties, and verify verbatim <code>source_url</code>,{" "}
            <code>observed_at</code>, and <code>attribution_note</code> on every excerpt.
          </p>
          <div className="rounded-lg border border-emerald-200 bg-white px-2.5 py-1.5 font-mono text-[10px] text-emerald-900">
            website + instagram + deep_research ≥ 3
          </div>
        </div>

        <div className="rounded-xl border border-cyan-200 bg-cyan-50/50 p-4 space-y-2">
          <div className="font-mono text-[11px] font-bold text-cyan-800">
            3 · STATISTICAL COMPARISON WORKFLOW
          </div>
          <div className="font-bold text-slate-900">Factual Balance &amp; Term-Overlap Metrics</div>
          <p className="text-slate-700 leading-relaxed">
            <code>unified_party_evidence.py</code> merges evidence into schema <code>party_evidence</code>.{" "}
            <code>british_isles_party_analytics.py</code> handles inventory lookup, and{" "}
            <code>party_discourse_statistics.py</code> computes <strong>Shannon entropy</strong> (channel balance),{" "}
            <strong>Jaccard term overlap</strong>, and side-by-side verbatim excerpts—never scoring parties.
          </p>
          <div className="rounded-lg border border-cyan-200 bg-white px-2.5 py-1.5 font-mono text-[10px] text-cyan-900">
            read_only=True · ?-parameterized SQL
          </div>
        </div>
      </div>

      {/* Interactive Multi-Source Balance Checklist */}
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 className="text-sm font-bold text-slate-900">
              Interactive Multi-Source Balance Check
            </h4>
            <p className="text-[11px] text-slate-600">
              Verify your sample design before drawing any descriptive comparison.
            </p>
          </div>
          <span
            className={
              "rounded-full px-3 py-1 text-[11px] font-bold " +
              (meetsBalanceProtocol
                ? "bg-emerald-100 text-emerald-900"
                : "bg-amber-100 text-amber-900")
            }
          >
            {meetsBalanceProtocol
              ? `BALANCED PROTOCOL MET (${channelCount}/3 channels)`
              : `IMBALANCE FLAG: ${channelCount}/3 channels${!channelsChecked.pairedContrast || !channelsChecked.verbatimCitation ? " · check pairing & citations" : ""}`}
          </span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5 text-xs">
          {(
            [
              ["website", "Official Website"],
              ["instagram", "Public Instagram"],
              ["deepResearch", "PUBLIC Deep Research"],
              ["pairedContrast", "Related + Contrasting Pair"],
              ["verbatimCitation", "Verbatim URL & Date"],
            ] as const
          ).map(([key, label]) => (
            <label
              key={key}
              className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 font-medium text-slate-800 hover:border-indigo-300"
            >
              <input
                type="checkbox"
                checked={channelsChecked[key]}
                onChange={(e) =>
                  setChannelsChecked((prev) => ({ ...prev, [key]: e.target.checked }))
                }
                className="h-3.5 w-3.5 rounded border-slate-300 text-indigo-600"
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Interactive Jurisdiction Switcher (EN / IE / NI) */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h4 className="text-base font-bold text-slate-900">
              Upcoming Election Sample Comparison Designs (EN · IE · NI)
            </h4>
            <p className="text-xs text-slate-600">
              Neutral paired templates using verified handles from <code>allowlist_parties.yaml</code>.
            </p>
          </div>
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Jurisdiction selector">
            {(["EN", "IE", "NI"] as const).map((code) => (
              <button
                key={code}
                type="button"
                role="tab"
                aria-selected={jur === code}
                onClick={() => setJur(code)}
                className={
                  "rounded-lg border px-3.5 py-1.5 text-xs font-bold transition " +
                  (jur === code
                    ? "border-indigo-700 bg-indigo-700 text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
                }
              >
                {JURISDICTIONS[code].label}
              </button>
            ))}
          </div>
        </div>

        {/* Jurisdiction Overview Banner */}
        <div className="rounded-xl border border-indigo-100 bg-indigo-50/50 p-4 text-xs space-y-1.5">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span className="font-bold text-indigo-950">{profile.legislature}</span>
            <span className="text-indigo-800">{profile.electoralSystem}</span>
            <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-indigo-900 border border-indigo-200">
              {profile.nextElectionWindow}
            </span>
          </div>
          <p className="text-slate-700">{profile.neutralContextNote}</p>
        </div>

        {/* Pair Selector Tabs */}
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
          {profile.comparisons.map((comp) => {
            const active = comp.id === activeComparison.id;
            return (
              <button
                key={comp.id}
                type="button"
                onClick={() => setSelectedPairId(comp.id)}
                className={
                  "rounded-xl border p-3 text-left text-xs transition " +
                  (active
                    ? "border-indigo-600 bg-indigo-50/70 ring-1 ring-indigo-500/30"
                    : "border-slate-200 bg-white hover:border-indigo-300")
                }
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={
                      "rounded-full px-2 py-0.5 text-[10px] font-bold uppercase " +
                      (comp.pairKind === "contrasting"
                        ? "bg-amber-100 text-amber-900"
                        : "bg-cyan-100 text-cyan-900")
                    }
                  >
                    {comp.pairKind}
                  </span>
                  <span className="font-mono text-[10px] text-slate-500">
                    @{comp.partyA} ↔ @{comp.partyB}
                  </span>
                </div>
                <div className="mt-1.5 font-bold text-slate-900">{comp.sharedTopic}</div>
              </button>
            );
          })}
        </div>

        {/* Side-by-Side Neutral Paired Comparison Card */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-2 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-slate-900">{partyA?.name ?? `@${activeComparison.partyA}`}</span>
              <span className="font-mono text-[11px] font-semibold text-indigo-700">
                @{activeComparison.partyA}
              </span>
            </div>
            <p className="text-slate-700 leading-relaxed">{activeComparison.framingA}</p>
            {partyA ? (
              <div className="pt-1 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <a
                  href={partyA.sourceUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-indigo-700 hover:underline truncate"
                >
                  {partyA.sourceUrl}
                </a>
                <span>verified {partyA.verifiedAt}</span>
              </div>
            ) : null}
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-2 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-slate-900">{partyB?.name ?? `@${activeComparison.partyB}`}</span>
              <span className="font-mono text-[11px] font-semibold text-indigo-700">
                @{activeComparison.partyB}
              </span>
            </div>
            <p className="text-slate-700 leading-relaxed">{activeComparison.framingB}</p>
            {partyB ? (
              <div className="pt-1 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <a
                  href={partyB.sourceUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-indigo-700 hover:underline truncate"
                >
                  {partyB.sourceUrl}
                </a>
                <span>verified {partyB.verifiedAt}</span>
              </div>
            ) : null}
          </div>
        </div>

        {/* Verification Checklist for Active Comparison */}
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-2 text-xs">
          <div className="font-bold text-emerald-950">
            Verification Steps · {activeComparison.pairLabel}
          </div>
          <ul className="list-disc pl-5 space-y-1 text-emerald-900">
            {activeComparison.verificationSteps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ul>
        </div>

        {/* Verified Allowlist Handles Directory for Selected Jurisdiction */}
        <div className="space-y-2">
          <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
            Verified {profile.code} Handles (`allowlist_parties.yaml` · {profile.parties.length} parties)
          </div>
          <div className="flex flex-wrap gap-2">
            {profile.parties.map((p) => (
              <a
                key={p.handle}
                href={p.sourceUrl}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-800 hover:border-indigo-400 hover:bg-indigo-50/40 transition"
                title={`Verified ${p.verifiedAt} — ${p.sourceUrl}`}
              >
                <span className="font-semibold">{p.name}</span>{" "}
                <span className="font-mono text-indigo-700">@{p.handle}</span>
              </a>
            ))}
          </div>
        </div>
      </div>

      {/* Reproducible CLI Snippet */}
      <details className="rounded-xl border border-slate-200 bg-slate-950 text-slate-100">
        <summary className="cursor-pointer px-4 py-2.5 text-xs font-semibold text-emerald-300 select-none">
          Show Reproducible Local CLI / Python Workflow (Offline-First &amp; Read-Only)
        </summary>
        <pre className="overflow-x-auto px-4 pb-4 pt-1 text-[11px] leading-relaxed text-emerald-200 font-mono">
          {WORKFLOW_SNIPPET}
        </pre>
      </details>
    </section>
  );
}
