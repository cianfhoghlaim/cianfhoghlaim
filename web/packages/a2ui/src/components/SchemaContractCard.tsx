/**
 * SchemaContractCard — Declarative A2UI v1.0 card for Pydantic v2 / Zod v4
 * structured-output contracts (`schemas_src` + `@cianfhoghlaim/contracts`).
 */
import * as React from "react";

export interface SchemaFieldRow {
  name: string;
  type: string;
  required?: boolean;
  description?: string;
}

export interface SchemaContractCardProps {
  name: string;
  kind?: "model" | "enum" | "extractor";
  modulePath?: string;
  fields?: ReadonlyArray<SchemaFieldRow>;
  clientTier?: string;
  schemaHash?: string;
  onTryInLab?: (name: string) => void;
}

export function SchemaContractCard({
  name,
  kind = "model",
  modulePath = "schemas_src.types",
  fields = [],
  clientTier = "Pydantic v2 + Zod v4",
  schemaHash,
  onTryInLab,
}: SchemaContractCardProps): React.ReactElement {
  return (
    <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 text-xs space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="cf-eyebrow text-[10px]">
            {kind.toUpperCase()} · {modulePath}
          </div>
          <div className="mt-0.5 font-mono text-sm font-bold text-[var(--cf-text)]">{name}</div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="cf-chip cf-chip-accent font-mono text-[10px]">{clientTier}</span>
          {schemaHash ? (
            <span className="cf-chip font-mono text-[10px]">#{schemaHash}</span>
          ) : null}
        </div>
      </div>

      {fields.length > 0 ? (
        <div className="overflow-x-auto rounded-lg border border-[var(--cf-border)]">
          <table className="w-full min-w-[360px] text-left text-[11px]">
            <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
              <tr>
                <th className="px-2.5 py-1.5 font-semibold">Field</th>
                <th className="px-2.5 py-1.5 font-semibold">Type</th>
                <th className="px-2.5 py-1.5 font-semibold">Req</th>
                <th className="px-2.5 py-1.5 font-semibold">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--cf-border)]/70">
              {fields.slice(0, 8).map((f) => (
                <tr key={f.name}>
                  <td className="px-2.5 py-1.5 font-mono font-semibold text-[var(--cf-text)]">
                    {f.name}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono text-[var(--cf-accent)]">{f.type}</td>
                  <td className="px-2.5 py-1.5 font-mono text-[var(--cf-text-muted)]">
                    {f.required ? "yes" : "opt"}
                  </td>
                  <td className="px-2.5 py-1.5 text-[var(--cf-text-muted)]">
                    {f.description || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {onTryInLab ? (
        <div className="pt-1">
          <button
            type="button"
            onClick={() => onTryInLab(name)}
            className="cf-btn cf-btn-quiet cursor-pointer text-[11px]"
          >
            Test in Transformers.js 4.4 Lab →
          </button>
        </div>
      ) : null}
    </div>
  );
}
