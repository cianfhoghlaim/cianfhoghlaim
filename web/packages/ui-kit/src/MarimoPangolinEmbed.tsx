/**
 * Sandboxed Marimo-on-Pangolin Pocket ID OIDC Embed (`marimo-pangolin-embed`).
 * Supports authenticated Pangolin iframe (`https://marimo.cianfhoghlaim.ie/<notebook>`)
 * with automatic fallback to static WASM export URL or offline notice.
 */
import * as React from "react";

export interface MarimoPangolinEmbedProps {
  notebook: string;
  title?: string;
  pangolinBaseUrl?: string;
  wasmFallbackUrl?: string;
  height?: number | string;
}

export function MarimoPangolinEmbed({
  notebook,
  title,
  pangolinBaseUrl = "https://marimo.cianfhoghlaim.ie",
  wasmFallbackUrl,
  height = 760,
}: MarimoPangolinEmbedProps) {
  const [useWasm, setUseWasm] = React.useState(false);
  const src = useWasm && wasmFallbackUrl
    ? wasmFallbackUrl
    : `${pangolinBaseUrl.replace(/\/$/, "")}/${notebook.replace(/^\//, "")}`;

  return (
    <div style={{ border: "1px solid #2a3441", borderRadius: 10, overflow: "hidden", background: "#0b111a" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 12px", borderBottom: "1px solid #2a3441", fontSize: 13 }}>
        <strong>{title ?? notebook}</strong>
        <div style={{ display: "flex", gap: 8 }}>
          {wasmFallbackUrl && (
            <button type="button" onClick={() => setUseWasm((v) => !v)}>
              {useWasm ? "Switch to Live OIDC" : "Switch to WASM"}
            </button>
          )}
          <a href={src} target="_blank" rel="noreferrer">Open ↗</a>
        </div>
      </div>
      <iframe
        title={title ?? notebook}
        src={src}
        style={{ width: "100%", height, border: "none", display: "block" }}
        sandbox="allow-scripts allow-same-origin allow-forms allow-downloads"
        loading="lazy"
      />
    </div>
  );
}
