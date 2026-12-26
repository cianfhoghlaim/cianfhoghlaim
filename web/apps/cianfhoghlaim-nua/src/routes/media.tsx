// routes/media.tsx — Meaisínfhoghlaim File & Image Tagging Studio:
// Browse & filter photos/documents across Cianchosaint road safety, Apple Photos,
// and iPad annotated education artefacts; apply keyboard-driven tags or HITL
// AI-assisted tag proposals (Local Gemma 4 :8888 for vault items) persisted to
// `stedding/lakehouse/media_tags.duckdb`, and launch Media Studio / iPad / DocuSeal tools.

import { StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { useWorkbenchState } from "../copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../copilot/agui-bridge";
import { LineageStrip } from "../components/lineage";

export const Route = createFileRoute("/media" as never)({
  component: MediaTaggingStudioPage,
});

interface MediaAsset {
  asset_id: string;
  source: string;
  title: string;
  file_path: string;
  privacy_tier: "public" | "vault_zero_egress";
  tags: string[];
  review_status: string;
  notes: string;
  updated_at: string;
  metadata?: Record<string, unknown>;
}

interface MediaAssetsResponse {
  assets: MediaAsset[];
  total: number;
  tags_db: string;
}

interface AutoTagProposal {
  asset_id: string;
  suggested_tags: string[];
  privacy_tier: string;
  requires_hitl_approval: boolean;
}

const QUICK_TAGS = [
  "road_safety",
  "vehicle_plate",
  "school_zone",
  "document_scan",
  "annotated_exam",
  "paperless_route",
  "verified",
  "needs_followup",
] as const;

async function fetchMediaAssets(
  source: string,
  untaggedOnly: boolean,
): Promise<MediaAssetsResponse> {
  const params = new URLSearchParams({ source });
  if (untaggedOnly) params.set("untagged", "true");
  const res = await fetch(`${getApiBaseUrl()}/api/media/assets?${params}`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as MediaAssetsResponse;
}

export function MediaTaggingStudioPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const { updateState, setDockOpen } = useWorkbenchState();

  const [sourceFilter, setSourceFilter] = React.useState<string>("all");
  const [untaggedOnly, setUntaggedOnly] = React.useState(false);
  const [selectedIds, setSelectedIds] = React.useState<string[]>([]);
  const [activeIndex, setActiveIndex] = React.useState(0);
  const [customTagInput, setCustomTagInput] = React.useState("");
  const [notesInput, setNotesInput] = React.useState("");
  const [proposals, setProposals] = React.useState<AutoTagProposal[]>([]);
  const [proposalProvider, setProposalProvider] = React.useState<string>("");

  const assetsQuery = useQuery({
    queryKey: ["media", "assets", sourceFilter, untaggedOnly],
    queryFn: () => fetchMediaAssets(sourceFilter, untaggedOnly),
  });

  const assets = assetsQuery.data?.assets ?? [];
  const activeAsset: MediaAsset | undefined = assets[activeIndex] ?? assets[0];

  React.useEffect(() => {
    setNotesInput(activeAsset?.notes ?? "");
  }, [activeAsset?.asset_id, activeAsset?.notes]);

  // Keep Meta Copilot Dock synchronized with current media selection & privacy tier
  React.useEffect(() => {
    const hasVault =
      activeAsset?.privacy_tier === "vault_zero_egress" ||
      sourceFilter === "cianchosaint" ||
      sourceFilter === "apple_photos";
    updateState({
      mediaSource: sourceFilter,
      selectedAssetIds:
        selectedIds.length > 0
          ? selectedIds
          : activeAsset
            ? [activeAsset.asset_id]
            : [],
      privacyTier: hasVault ? "vault_zero_egress" : "public",
      activeAgent: "media_tagger",
    });
  }, [activeAsset, selectedIds, sourceFilter, updateState]);

  // Keyboard navigation: j / k to step through gallery items
  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT")
      ) {
        return;
      }
      if (e.key === "j" && assets.length > 0) {
        setActiveIndex((prev) => Math.min(prev + 1, assets.length - 1));
      } else if (e.key === "k" && assets.length > 0) {
        setActiveIndex((prev) => Math.max(prev - 1, 0));
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [assets.length]);

  const saveTagsMutation = useMutation({
    mutationFn: async (payload: {
      asset_id: string;
      tags: string[];
      review_status: string;
      notes: string;
      source: string;
      file_path: string;
      privacy_tier: string;
    }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/media/tags`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["media", "assets"] });
    },
  });

  const autoTagMutation = useMutation({
    mutationFn: async () => {
      const targetAssets =
        selectedIds.length > 0
          ? assets.filter((a) => selectedIds.includes(a.asset_id))
          : activeAsset
            ? [activeAsset]
            : [];
      const res = await fetch(`${getApiBaseUrl()}/api/media/auto-tag`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          assets: targetAssets.map((a) => ({
            asset_id: a.asset_id,
            title: a.title,
            source: a.source,
            privacy_tier: a.privacy_tier,
          })),
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as {
        proposals: AutoTagProposal[];
        provider: string;
      };
    },
    onSuccess: (data) => {
      setProposals(data.proposals ?? []);
      setProposalProvider(data.provider ?? "");
    },
  });

  function toggleTagOnActive(tag: string): void {
    if (!activeAsset) return;
    const exists = activeAsset.tags.includes(tag);
    const nextTags = exists
      ? activeAsset.tags.filter((t) => t !== tag)
      : [...activeAsset.tags, tag];
    saveTagsMutation.mutate({
      asset_id: activeAsset.asset_id,
      tags: nextTags,
      review_status: "approved",
      notes: notesInput,
      source: activeAsset.source,
      file_path: activeAsset.file_path,
      privacy_tier: activeAsset.privacy_tier,
    });
  }

  function approveProposal(proposal: AutoTagProposal): void {
    const asset = assets.find((a) => a.asset_id === proposal.asset_id);
    if (!asset) return;
    const merged = Array.from(
      new Set([...asset.tags, ...proposal.suggested_tags]),
    );
    saveTagsMutation.mutate({
      asset_id: asset.asset_id,
      tags: merged,
      review_status: "approved",
      notes: asset.notes,
      source: asset.source,
      file_path: asset.file_path,
      privacy_tier: asset.privacy_tier,
    });
    setProposals((prev) => prev.filter((p) => p.asset_id !== proposal.asset_id));
  }

  function toggleSelection(id: string): void {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  }

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold tracking-wider text-indigo-700 uppercase">
            Meaisínfhoghlaim · Interactive File &amp; Photo Tagging Studio
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            Media Tagger, OCR Triage &amp; Document Bridge
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Tag and triage images from Cianchosaint road safety, Apple Photos,
            and iPad annotated exams (<code>j</code>/<code>k</code> to step).
            Vault photos stay strictly on{" "}
            <strong>Local Gemma 4 (:8888)</strong> with Human-in-the-Loop
            approval before writing to <code>media_tags.duckdb</code>.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => autoTagMutation.mutate()}
            disabled={autoTagMutation.isPending || assets.length === 0}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {autoTagMutation.isPending
              ? "Proposing Tags…"
              : `AI Tag Selected (${selectedIds.length || (activeAsset ? 1 : 0)})`}
          </button>
          <button
            type="button"
            onClick={() => {
              updateState({ activeAgent: "media_tagger" });
              setDockOpen(true);
            }}
            className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
          >
            Open Copilot Tagger
          </button>
          <a
            href="https://files.cianfhoghlaim.ie"
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            iPad WebDAV ↗
          </a>
          <a
            href="https://forms.cianfhoghlaim.ie"
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            DocuSeal Forms ↗
          </a>
        </div>
      </header>
      <p className="cf-muted text-xs">Build: tagging studio that feeds the media-intel descriptor pipeline.</p>
      <LineageStrip routeId="media" />

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-slate-600">Source:</span>
          {(
            [
              ["all", "All Sources"],
              ["cianchosaint", "Cianchosaint Road Safety (Zero-Egress)"],
              ["apple_photos", "Apple Photos (Zero-Egress)"],
              ["education_ipad", "iPad Annotated Education"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => {
                setSourceFilter(key);
                setActiveIndex(0);
              }}
              className={
                "rounded-full px-3 py-1 font-medium transition " +
                (sourceFilter === key
                  ? "bg-slate-900 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200")
              }
            >
              {label}
            </button>
          ))}
        </div>

        <label className="flex cursor-pointer items-center gap-2 font-medium text-slate-700">
          <input
            type="checkbox"
            checked={untaggedOnly}
            onChange={(e) => setUntaggedOnly(e.target.checked)}
            className="rounded border-slate-300"
          />
          Untagged only ({assetsQuery.data?.total ?? 0} total)
        </label>
      </div>

      {proposals.length > 0 ? (
        <div className="space-y-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-indigo-900">
              Human-in-the-Loop AI Tag Proposals ({proposals.length}) · via{" "}
              <code>{proposalProvider}</code>
            </span>
            <button
              type="button"
              onClick={() => setProposals([])}
              className="text-indigo-700 hover:underline"
            >
              Dismiss
            </button>
          </div>
          <div className="space-y-1.5">
            {proposals.map((p) => (
              <div
                key={p.asset_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 ring-1 ring-indigo-200"
              >
                <div>
                  <span className="font-mono font-semibold text-slate-800">
                    {p.asset_id}
                  </span>{" "}
                  →{" "}
                  {p.suggested_tags.map((t) => (
                    <span
                      key={t}
                      className="mr-1 inline-block rounded bg-indigo-100 px-1.5 py-0.5 text-[11px] font-medium text-indigo-800"
                    >
                      #{t}
                    </span>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => approveProposal(p)}
                  className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
                >
                  Approve &amp; Save
                </button>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {assets.length === 0 ? (
        <StatusCard
          componentId="media-empty"
          title="No Media Assets Discovered Yet"
          message="Place photos in stedding/media/, run the Cianchosaint road safety intake (cianchosaint_road_lakehouse.duckdb), or stage iPad annotated PDFs in stedding/artifacts/education/annotated/."
          status="info"
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="space-y-2 lg:col-span-2">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
              {assets.map((asset, idx) => {
                const isActive = activeAsset?.asset_id === asset.asset_id;
                const isSelected = selectedIds.includes(asset.asset_id);
                const hasImageThumb =
                  asset.file_path &&
                  /\.(jpg|jpeg|png|webp|gif)$/i.test(asset.file_path);

                return (
                  <article
                    key={asset.asset_id}
                    onClick={() => setActiveIndex(idx)}
                    className={
                      "cursor-pointer rounded-xl border bg-white p-3 shadow-sm transition " +
                      (isActive
                        ? "border-indigo-500 ring-2 ring-indigo-200"
                        : "border-slate-200 hover:border-slate-300")
                    }
                  >
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onClick={(e) => e.stopPropagation()}
                        onChange={() => toggleSelection(asset.asset_id)}
                        aria-label={`Select ${asset.title}`}
                      />
                      <span
                        className={
                          "rounded px-1.5 py-0.5 text-[10px] font-semibold " +
                          (asset.privacy_tier === "vault_zero_egress"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-slate-100 text-slate-600")
                        }
                      >
                        {asset.privacy_tier === "vault_zero_egress"
                          ? "🔒 Zero-Egress"
                          : asset.source}
                      </span>
                    </div>

                    <div className="flex h-28 items-center justify-center overflow-hidden rounded-lg bg-slate-100 text-[11px] text-slate-400">
                      {hasImageThumb ? (
                        <img
                          src={`${getApiBaseUrl()}/api/media/thumbnail?path=${encodeURIComponent(asset.file_path)}`}
                          alt={asset.title}
                          loading="lazy"
                          className="h-full w-full object-cover"
                        />
                      ) : (
                        <span className="px-2 text-center font-mono">
                          {asset.title}
                        </span>
                      )}
                    </div>

                    <div className="mt-2 truncate text-xs font-semibold text-slate-900">
                      {asset.title}
                    </div>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {asset.tags.length > 0 ? (
                        asset.tags.slice(0, 4).map((t) => (
                          <span
                            key={t}
                            className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-medium text-indigo-700"
                          >
                            #{t}
                          </span>
                        ))
                      ) : (
                        <span className="text-[10px] italic text-slate-400">
                          untagged
                        </span>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          </div>

          {activeAsset ? (
            <aside className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div>
                <div className="text-[11px] font-semibold text-slate-500 uppercase">
                  Inspector · {activeAsset.source}
                </div>
                <h3 className="mt-0.5 break-all text-sm font-bold text-slate-900">
                  {activeAsset.title}
                </h3>
                <div className="mt-1 break-all font-mono text-[10px] text-slate-500">
                  {activeAsset.file_path || activeAsset.asset_id}
                </div>
              </div>

              <div>
                <div className="mb-1.5 text-xs font-semibold text-slate-700">
                  Quick Tags (click to toggle)
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {QUICK_TAGS.map((tag) => {
                    const active = activeAsset.tags.includes(tag);
                    return (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => toggleTagOnActive(tag)}
                        className={
                          "rounded-full px-2.5 py-1 text-[11px] font-medium transition " +
                          (active
                            ? "bg-indigo-600 text-white"
                            : "bg-slate-100 text-slate-700 hover:bg-slate-200")
                        }
                      >
                        #{tag}
                      </button>
                    );
                  })}
                </div>
              </div>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const clean = customTagInput.trim().replace(/^#/, "");
                  if (clean) {
                    toggleTagOnActive(clean);
                    setCustomTagInput("");
                  }
                }}
                className="flex gap-2"
              >
                <input
                  type="text"
                  value={customTagInput}
                  onChange={(e) => setCustomTagInput(e.target.value)}
                  placeholder="Add custom tag…"
                  className="flex-1 rounded-md border border-slate-300 px-2.5 py-1.5 text-xs"
                />
                <button
                  type="submit"
                  className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700"
                >
                  Add
                </button>
              </form>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Review Notes
                </label>
                <textarea
                  rows={3}
                  value={notesInput}
                  onChange={(e) => setNotesInput(e.target.value)}
                  placeholder="Optional triage or OCR notes…"
                  className="w-full rounded-md border border-slate-300 p-2 text-xs"
                />
                <button
                  type="button"
                  onClick={() =>
                    saveTagsMutation.mutate({
                      asset_id: activeAsset.asset_id,
                      tags: activeAsset.tags,
                      review_status: "approved",
                      notes: notesInput,
                      source: activeAsset.source,
                      file_path: activeAsset.file_path,
                      privacy_tier: activeAsset.privacy_tier,
                    })
                  }
                  className="mt-2 w-full rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                >
                  {saveTagsMutation.isPending
                    ? "Saving…"
                    : "Save Tags & Mark Approved"}
                </button>
              </div>
            </aside>
          ) : null}
        </div>
      )}
    </section>
  );
}

export default MediaTaggingStudioPage;
