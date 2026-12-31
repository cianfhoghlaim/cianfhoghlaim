/**
 * <ProvenanceSafeguardingDrawer> — Vis History & School Safeguarding Drawer.
 *
 * Displays all 5 Evidence Ladder rungs:
 * 1. Official PDF URL
 * 2. SHA-256 cryptographic digest (Evidence Ladder G7 gate)
 * 3. Page & Normalized Bounding Box
 * 4. Gemma 4 / Pydantic v2 Extraction & RAGAS Gate
 * 5. Statutory School Safeguarding Framework (jurisdiction-specific)
 */

import type {
  FormativeChamberChallenge,
  JurisdictionLanguageOption,
} from "../lib/formative_chambers";

export interface AttemptRevisionItem {
  readonly version: number;
  readonly masteryBp: number;
  readonly languageCode: string;
  readonly celticBonusBp: number;
  readonly attesterKind: "AI_AGENT" | "TEACHER_ORACLE" | "PEER_TUTOR";
  readonly provenanceSha256: string;
  readonly recordedAt: string;
}

export interface SelectiveShareGrant {
  readonly verifierId: string;
  readonly verifierLabel: string;
  readonly expiresAt: string;
  readonly active: boolean;
}

export interface ProvenanceSafeguardingDrawerProps {
  readonly open: boolean;
  readonly onClose: () => void;
  readonly challenge: FormativeChamberChallenge;
  readonly jurisdictionOption: JurisdictionLanguageOption;
  readonly attemptRevisions?: readonly AttemptRevisionItem[];
  readonly shareGrants?: readonly SelectiveShareGrant[];
  readonly onRevokeGrant?: (verifierId: string) => void;
}

export function ProvenanceSafeguardingDrawer({
  open,
  onClose,
  challenge,
  jurisdictionOption,
  attemptRevisions = [],
  shareGrants = [],
  onRevokeGrant,
}: ProvenanceSafeguardingDrawerProps) {
  if (!open) return null;

  const { evidence } = challenge;
  const bboxStr = `[${evidence.bbox.map((n) => n.toFixed(2)).join(", ")}]`;

  return (
    <aside
      role="dialog"
      aria-modal="true"
      aria-label="Vis History & School Safeguarding"
      data-testid="provenance-safeguarding-drawer"
      className="mt-4 rounded-xl border border-teal-500/50 bg-slate-900/95 p-5 text-slate-100 shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div>
          <h3 className="text-lg font-semibold text-teal-300">
            Vis History &amp; School Safeguarding — 5-Rung Evidence Ladder
          </h3>
          <p className="text-xs text-slate-400">
            Learning Outcome {challenge.loCode} · Jurisdiction {jurisdictionOption.jurisdiction} (
            {jurisdictionOption.nativeName})
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          data-testid="close-provenance-drawer"
          className="rounded-md border border-slate-700 bg-slate-800 px-3 py-1 text-xs font-medium text-slate-200 hover:border-teal-400"
        >
          Close
        </button>
      </div>

      <ol className="mt-4 space-y-3 text-sm" data-testid="evidence-ladder-rungs">
        <li
          data-testid="evidence-rung-1"
          className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-teal-400">
            Rung 1 · Official PDF URL
          </span>
          <p className="mt-1 text-xs text-slate-300">{evidence.authorityPublisher}</p>
          <a
            href={evidence.officialPdfUrl}
            target="_blank"
            rel="noreferrer"
            className="mt-1 block break-all font-mono text-xs text-sky-400 underline"
          >
            {evidence.officialPdfUrl}
          </a>
        </li>

        <li
          data-testid="evidence-rung-2"
          className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-teal-400">
            Rung 2 · SHA-256 (Evidence Ladder Gate G7 Verified)
          </span>
          <p className="mt-1 break-all font-mono text-xs text-amber-300">{evidence.sha256}</p>
        </li>

        <li
          data-testid="evidence-rung-3"
          className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-teal-400">
            Rung 3 · Page &amp; BBox
          </span>
          <p className="mt-1 font-mono text-xs text-slate-200">
            Page {evidence.page} · Normalized BBox {bboxStr}
          </p>
        </li>

        <li
          data-testid="evidence-rung-4"
          className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-teal-400">
            Rung 4 · Gemma 4 / Pydantic v2 Extraction &amp; RAGAS Gate
          </span>
          <p className="mt-1 font-mono text-xs text-slate-200">
            VLM: {evidence.vlmModel} · Pipeline: {evidence.pyFunction}
          </p>
          <p className="mt-1 text-xs text-emerald-300">
            RAGAS Faithfulness: {(evidence.ragasFaithfulness * 100).toFixed(1)}% (Gate ≥ 85%) ·
            ANAM ΔE Color Anchor: {evidence.ragasColorAnchorDeltaE.toFixed(1)} · Shippable Raw
            Pixels: false
          </p>
        </li>

        <li
          data-testid="evidence-rung-5"
          className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-teal-400">
            Rung 5 · Statutory School Safeguarding Framework
          </span>
          <p className="mt-1 text-xs text-slate-200">
            {jurisdictionOption.statutorySafeguardingFramework}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            Zero-PII student pseudonymisation active · Age-bounded syllabus-only tutor guardrails ·
            Daily Merkle credential audit root anchored.
          </p>
        </li>
      </ol>

      {attemptRevisions.length > 0 && (
        <section
          data-testid="attempt-revision-chain"
          className="mt-4 rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-amber-300">
            Attempt Revision Chain (Cap 50 · Hashes-Only)
          </span>
          <ol className="mt-2 space-y-2 text-xs">
            {attemptRevisions.map((rev) => (
              <li
                key={rev.version}
                className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-900/70 px-2.5 py-1.5"
              >
                <span className="font-mono text-slate-200">
                  v{rev.version} · {(rev.masteryBp / 100).toFixed(0)}% · {rev.languageCode}
                  {rev.celticBonusBp >= 15000 ? " · 1.5× ANAM" : ""}
                </span>
                <span className="font-mono text-slate-400">
                  {rev.attesterKind} · {rev.provenanceSha256.slice(0, 12)}…
                </span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {shareGrants.length > 0 && (
        <section
          data-testid="selective-share-grants"
          className="mt-4 rounded-lg border border-slate-800 bg-slate-950/70 p-3"
        >
          <span className="font-mono text-xs uppercase text-sky-300">
            Selective Share Grants (Time-Bounded canAccess ACL)
          </span>
          <ul className="mt-2 space-y-2 text-xs">
            {shareGrants.map((grant) => (
              <li
                key={grant.verifierId}
                className="flex items-center justify-between gap-2 rounded border border-slate-800 bg-slate-900/70 px-2.5 py-1.5"
              >
                <span className="text-slate-200">
                  {grant.verifierLabel} · expires {grant.expiresAt}
                </span>
                {grant.active && onRevokeGrant ? (
                  <button
                    type="button"
                    data-testid={`revoke-grant-${grant.verifierId}`}
                    onClick={() => onRevokeGrant(grant.verifierId)}
                    className="rounded border border-rose-500/50 bg-rose-950/60 px-2 py-0.5 text-rose-200 hover:bg-rose-900/70"
                  >
                    Revoke
                  </button>
                ) : (
                  <span className="font-mono text-slate-500">
                    {grant.active ? "Active" : "Revoked"}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </aside>
  );
}
