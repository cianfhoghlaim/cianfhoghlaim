/**
 * Tiny, dependency-free, XSS-safe Markdown renderer for repository READMEs.
 *
 * Safety model: output is built exclusively from React elements (never
 * `dangerouslySetInnerHTML`), raw HTML in the source is stripped to text, URLs are
 * restricted to http(s)/mailto, and images to https. Relative links are rewritten to
 * in-app `/repo?path=` routes (known directories) or to GitHub blob/tree URLs;
 * relative images become raw.githubusercontent.com URLs.
 */
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { GITHUB_RAW, GITHUB_REPO, normalizePath } from "./model";

export interface MarkdownContext {
  /** Repo-relative directory that contains the README (`""` = root). */
  baseDir: string;
  /** Known directory paths in the snapshot (normalised, `""` = root). */
  knownDirs: ReadonlySet<string>;
}

type LinkTarget =
  | { kind: "internal"; path: string }
  | { kind: "external"; href: string }
  | { kind: "anchor"; id: string }
  | { kind: "none" };

function resolveRelative(baseDir: string, href: string): string | null {
  const clean = href.split("#")[0]?.split("?")[0] ?? "";
  if (clean === "") return null;
  const parts = clean.startsWith("/") ? [] : normalizePath(baseDir).split("/").filter(Boolean);
  for (const seg of clean.split("/")) {
    if (seg === "" || seg === ".") continue;
    if (seg === "..") {
      if (parts.length === 0) return null;
      parts.pop();
    } else {
      parts.push(seg);
    }
  }
  return parts.join("/");
}

function classifyLink(rawHref: string, ctx: MarkdownContext): LinkTarget {
  const href = rawHref.trim();
  if (href === "") return { kind: "none" };
  if (href.startsWith("#")) return { kind: "anchor", id: href.slice(1) };
  if (/^(https?:)?\/\//i.test(href)) {
    return { kind: "external", href: href.startsWith("//") ? `https:${href}` : href };
  }
  if (/^mailto:/i.test(href)) return { kind: "external", href };
  if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return { kind: "none" }; // javascript:, data:, file:, ...
  const resolved = resolveRelative(ctx.baseDir, href);
  if (resolved === null) return { kind: "none" };
  if (ctx.knownDirs.has(resolved)) return { kind: "internal", path: resolved };
  const hasTrailingSlash = href.split("#")[0]?.split("?")[0]?.endsWith("/") ?? false;
  const kind = hasTrailingSlash ? "tree" : "blob";
  return { kind: "external", href: `${GITHUB_REPO}/${kind}/main/${resolved}` };
}

function resolveImage(rawSrc: string, ctx: MarkdownContext): string | null {
  const src = rawSrc.trim();
  if (/^https:\/\//i.test(src)) return src;
  if (/^[a-z][a-z0-9+.-]*:/i.test(src) || src.startsWith("//")) return null;
  const resolved = resolveRelative(ctx.baseDir, src);
  return resolved === null ? null : `${GITHUB_RAW}/${resolved}`;
}

function decodeEntities(text: string): string {
  return text
    .replace(/&nbsp;/g, " ")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");
}

function stripHtml(text: string): string {
  return decodeEntities(text.replace(/<!--[\s\S]*?-->/g, "").replace(/<\/?[a-zA-Z][^>]*>/g, ""));
}

export function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/<[^>]*>/g, "")
    .replace(/[`*_~[\]()]/g, "")
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .trim()
    .replace(/\s+/g, "-");
}

function scrollToId(id: string): void {
  if (typeof document === "undefined") return;
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

const INLINE_RE =
  /(`+)([\s\S]*?[^`])\1(?!`)|!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)|\[((?:[^[\]]|\[[^\]]*\])*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)|(https?:\/\/[^\s<>)\]]+)|\*\*([^*]+?)\*\*|__([^_]+?)__|~~([^~]+?)~~|\*([^*\s][^*]*?)\*|(?<![A-Za-z0-9])_([^_\s][^_]*?)_(?![A-Za-z0-9])/g;

const EXTERNAL_PROPS = { target: "_blank", rel: "noopener noreferrer" } as const;

function renderLink(
  target: LinkTarget,
  children: React.ReactNode,
  key: string,
): React.ReactNode {
  switch (target.kind) {
    case "internal":
      return (
        <Link
          key={key}
          to={"/repo" as never}
          search={(target.path === "" ? {} : { path: target.path }) as never}
          className="cf-link"
        >
          {children}
        </Link>
      );
    case "external":
      return (
        <a key={key} href={target.href} className="cf-link" {...EXTERNAL_PROPS}>
          {children}
        </a>
      );
    case "anchor":
      return (
        <a
          key={key}
          href={`#${target.id}`}
          className="cf-link"
          onClick={(e) => {
            e.preventDefault();
            scrollToId(target.id);
          }}
        >
          {children}
        </a>
      );
    default:
      return <span key={key}>{children}</span>;
  }
}

export function renderInline(
  text: string,
  ctx: MarkdownContext,
  keyPrefix = "i",
): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  let last = 0;
  let idx = 0;
  const pushText = (chunk: string): void => {
    const cleaned = stripHtml(chunk);
    if (cleaned !== "") out.push(cleaned);
  };
  const re = new RegExp(INLINE_RE.source, INLINE_RE.flags);
  let m: RegExpExecArray | null = re.exec(text);
  while (m !== null) {
    if (m.index > last) pushText(text.slice(last, m.index));
    const key = `${keyPrefix}-${idx}`;
    idx += 1;
    if (m[2] !== undefined) {
      out.push(
        <code
          key={key}
          className="break-words rounded bg-[var(--cf-surface-2)] px-1 py-0.5 font-mono text-[0.85em]"
        >
          {m[2].trim()}
        </code>,
      );
    } else if (m[4] !== undefined) {
      const src = resolveImage(m[4], ctx);
      const alt = decodeEntities(m[3] ?? "");
      if (src !== null) {
        out.push(
          <img
            key={key}
            src={src}
            alt={alt}
            loading="lazy"
            referrerPolicy="no-referrer"
            className="inline-block max-w-full align-middle"
          />,
        );
      } else if (alt) {
        out.push(alt);
      }
    } else if (m[6] !== undefined) {
      out.push(
        renderLink(classifyLink(m[6], ctx), renderInline(m[5] ?? "", ctx, key), key),
      );
    } else if (m[7] !== undefined) {
      const url = m[7].replace(/[.,;:!?]+$/, "");
      out.push(renderLink({ kind: "external", href: url }, url, key));
      last = m.index + url.length;
      re.lastIndex = last;
      m = re.exec(text);
      continue;
    } else if (m[8] !== undefined || m[9] !== undefined) {
      out.push(<strong key={key}>{renderInline(m[8] ?? m[9] ?? "", ctx, key)}</strong>);
    } else if (m[10] !== undefined) {
      out.push(<del key={key}>{renderInline(m[10], ctx, key)}</del>);
    } else if (m[11] !== undefined || m[12] !== undefined) {
      out.push(<em key={key}>{renderInline(m[11] ?? m[12] ?? "", ctx, key)}</em>);
    }
    last = m.index + m[0].length;
    m = re.exec(text);
  }
  if (last < text.length) pushText(text.slice(last));
  return out;
}

// ---------------------------------------------------------------------------
// Block parsing
// ---------------------------------------------------------------------------

const FENCE_RE = /^\s{0,3}(`{3,}|~{3,})\s*([\w+#.-]*)/;
const HEADING_RE = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/;
const HR_RE = /^\s{0,3}([-*_])(?:\s*\1){2,}\s*$/;
const LIST_RE = /^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$/;
const TABLE_SEP_RE = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;

function splitRow(line: string): string[] {
  let l = line.trim();
  if (l.startsWith("|")) l = l.slice(1);
  if (l.endsWith("|")) l = l.slice(0, -1);
  return l.split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, "|"));
}

function indentOf(line: string): number {
  const m = /^(\s*)/.exec(line);
  return (m?.[1] ?? "").replace(/\t/g, "    ").length;
}

function isBlockStart(line: string, next: string | undefined): boolean {
  return (
    FENCE_RE.test(line) ||
    HEADING_RE.test(line) ||
    HR_RE.test(line) ||
    LIST_RE.test(line) ||
    /^\s{0,3}>/.test(line) ||
    (line.includes("|") && next !== undefined && TABLE_SEP_RE.test(next))
  );
}

function renderBlocks(lines: string[], ctx: MarkdownContext, keyPrefix: string): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  let i = 0;
  let n = 0;
  const nextKey = (): string => {
    n += 1;
    return `${keyPrefix}-${n}`;
  };

  while (i < lines.length) {
    const line = lines[i] ?? "";

    if (line.trim() === "") {
      i += 1;
      continue;
    }

    // HTML comments (possibly multi-line)
    if (line.trim().startsWith("<!--")) {
      while (i < lines.length && !(lines[i] ?? "").includes("-->")) i += 1;
      i += 1;
      continue;
    }

    // Fenced code
    const fence = FENCE_RE.exec(line);
    if (fence) {
      const marker = fence[1] ?? "```";
      const lang = fence[2] ?? "";
      const body: string[] = [];
      i += 1;
      while (i < lines.length && !(lines[i] ?? "").trim().startsWith(marker)) {
        body.push(lines[i] ?? "");
        i += 1;
      }
      i += 1;
      out.push(
        <div
          key={nextKey()}
          className="relative my-4 max-w-full overflow-hidden rounded-xl border"
          style={{
            background: "var(--cf-code-bg)",
            borderColor: "var(--cf-code-border)",
          }}
        >
          {lang ? (
            <span
              className="absolute right-2.5 top-2 rounded px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider"
              style={{
                background: "rgb(255 255 255 / 0.08)",
                color: "#90a4ab",
              }}
            >
              {lang}
            </span>
          ) : null}
          <pre
            className="max-w-full overflow-x-auto p-4 text-[0.8rem] leading-relaxed"
            style={{ color: "var(--cf-code-text)" }}
          >
            <code data-lang={lang || undefined} className="font-mono">
              {body.join("\n")}
            </code>
          </pre>
        </div>,
      );
      continue;
    }

    // Heading
    const heading = HEADING_RE.exec(line);
    if (heading) {
      const level = (heading[1] ?? "#").length;
      const raw = heading[2] ?? "";
      const id = slugify(raw);
      const cls =
        level === 1
          ? "cf-display mt-8 mb-3 text-2xl font-bold tracking-tight"
          : level === 2
            ? "cf-display mt-7 mb-2.5 border-b border-[var(--cf-border)] pb-1.5 text-xl font-bold"
            : "mt-5 mb-2 text-base font-semibold text-[var(--cf-text)]";
      const children = renderInline(raw, ctx, nextKey());
      const props = { key: nextKey(), id, className: cls };
      out.push(
        level === 1 ? (
          <h2 {...props}>{children}</h2>
        ) : level === 2 ? (
          <h3 {...props}>{children}</h3>
        ) : level === 3 ? (
          <h4 {...props}>{children}</h4>
        ) : (
          <h5 {...props}>{children}</h5>
        ),
      );
      i += 1;
      continue;
    }

    // Horizontal rule
    if (HR_RE.test(line)) {
      out.push(<hr key={nextKey()} className="my-4 border-[var(--cf-border)]" />);
      i += 1;
      continue;
    }

    // Table
    if (line.includes("|") && TABLE_SEP_RE.test(lines[i + 1] ?? "")) {
      const header = splitRow(line);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && (lines[i] ?? "").includes("|") && (lines[i] ?? "").trim() !== "") {
        rows.push(splitRow(lines[i] ?? ""));
        i += 1;
      }
      const tk = nextKey();
      out.push(
        <div key={tk} className="my-3 max-w-full overflow-x-auto">
          <table className="min-w-full border-collapse text-sm">
            <thead>
              <tr>
                {header.map((cell, c) => (
                  <th
                    key={`${tk}-h${c}`}
                    className="border border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-2.5 py-1.5 text-left font-semibold"
                  >
                    {renderInline(cell, ctx, `${tk}-h${c}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, r) => (
                <tr key={`${tk}-r${r}`}>
                  {header.map((_, c) => (
                    <td
                      key={`${tk}-r${r}c${c}`}
                      className="border border-[var(--cf-border)] px-2.5 py-1.5 align-top"
                    >
                      {renderInline(row[c] ?? "", ctx, `${tk}-r${r}c${c}`)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }

    // Blockquote
    if (/^\s{0,3}>/.test(line)) {
      const quoted: string[] = [];
      while (i < lines.length && /^\s{0,3}>/.test(lines[i] ?? "")) {
        quoted.push((lines[i] ?? "").replace(/^\s{0,3}>\s?/, ""));
        i += 1;
      }
      out.push(
        <blockquote
          key={nextKey()}
          className="my-4 rounded-r-lg border-l-[3px] px-4 py-2.5 text-[var(--cf-text-muted)]"
          style={{
            borderLeftColor: "var(--cf-gold)",
            background: "var(--cf-surface-2)",
          }}
        >
          {renderBlocks(quoted, ctx, nextKey())}
        </blockquote>,
      );
      continue;
    }

    // List
    const listMatch = LIST_RE.exec(line);
    if (listMatch) {
      const baseIndent = indentOf(line);
      const ordered = /\d/.test(listMatch[2] ?? "");
      const items: string[][] = [];
      let current: string[] | null = null;
      while (i < lines.length) {
        const l = lines[i] ?? "";
        const lm = LIST_RE.exec(l);
        if (l.trim() === "") {
          // blank line: continue list only if next non-blank is indented/list item
          let j = i + 1;
          while (j < lines.length && (lines[j] ?? "").trim() === "") j += 1;
          const nl = lines[j] ?? "";
          if (j < lines.length && (indentOf(nl) > baseIndent || (LIST_RE.test(nl) && indentOf(nl) >= baseIndent))) {
            if (current) current.push("");
            i = j;
            continue;
          }
          break;
        }
        if (lm && indentOf(l) === baseIndent) {
          current = [lm[3] ?? ""];
          items.push(current);
          i += 1;
          continue;
        }
        if (indentOf(l) > baseIndent && current) {
          current.push(l.slice(Math.min(indentOf(l), baseIndent + 2)).replace(/^\s{0,2}/, (s) => (indentOf(l) > baseIndent + 2 ? s : "")));
          current[current.length - 1] = l.replace(/\t/g, "    ").slice(baseIndent + (indentOf(l) >= baseIndent + 2 ? 2 : 0));
          i += 1;
          continue;
        }
        if (indentOf(l) > baseIndent || (indentOf(l) === baseIndent && !lm && current && !isBlockStart(l, lines[i + 1]))) {
          // lazy continuation line
          if (current) current.push(l.trim());
          i += 1;
          continue;
        }
        break;
      }
      const lk = nextKey();
      const listItems = items.map((itemLines, idx) => {
        const first = itemLines[0] ?? "";
        const task = /^\[([ xX])\]\s+/.exec(first);
        const body = task ? [first.replace(/^\[[ xX]\]\s+/, ""), ...itemLines.slice(1)] : itemLines;
        const blocks = renderBlocks(body, ctx, `${lk}-${idx}`);
        // tight list: unwrap a lone paragraph
        return (
          <li key={`${lk}-${idx}`} className="my-0.5">
            {task ? (
              <span aria-hidden className="mr-1.5">
                {task[1] === " " ? "☐" : "☑"}
              </span>
            ) : null}
            {blocks}
          </li>
        );
      });
      out.push(
        ordered ? (
          <ol key={lk} className="my-2 list-decimal space-y-0.5 pl-6">
            {listItems}
          </ol>
        ) : (
          <ul key={lk} className="my-2 list-disc space-y-0.5 pl-6">
            {listItems}
          </ul>
        ),
      );
      continue;
    }

    // Paragraph (also swallows stray raw-HTML lines as plain text)
    const para: string[] = [];
    while (i < lines.length) {
      const l = lines[i] ?? "";
      if (l.trim() === "") break;
      if (para.length > 0 && isBlockStart(l, lines[i + 1])) break;
      para.push(l.trim());
      i += 1;
    }
    const joined = para.join(" ");
    const pk = nextKey();
    const children = renderInline(joined, ctx, pk);
    if (stripHtml(joined).trim() === "" && !/!\[/.test(joined)) continue;
    out.push(
      <p key={pk} className="my-2 leading-relaxed">
        {children}
      </p>,
    );
  }
  return out;
}

export function MarkdownView({
  source,
  baseDir,
  knownDirs,
}: {
  source: string;
  baseDir: string;
  knownDirs: ReadonlySet<string>;
}): React.ReactElement {
  const nodes = React.useMemo(
    () => renderBlocks(source.replace(/\r\n?/g, "\n").split("\n"), { baseDir, knownDirs }, "md"),
    [source, baseDir, knownDirs],
  );
  return (
    <div className="cf-markdown min-w-0 max-w-full break-words text-sm text-[var(--cf-text)]">
      {nodes}
    </div>
  );
}
