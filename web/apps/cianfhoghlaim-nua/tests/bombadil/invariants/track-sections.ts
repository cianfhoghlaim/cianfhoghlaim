import { always } from "@antithesishq/bombadil";
import { extract } from "@antithesishq/bombadil/browser";

const bodyText = extract((state) => (state.document.body?.innerText ?? ""));

const track1Block = extract((state) => {
  const el = state.document.querySelector("section[aria-labelledby='track1-h']");
  return el ? (el as HTMLElement).innerText : "";
});

const track2Block = extract((state) => {
  const el = state.document.querySelector("[data-track2-preview='true']");
  return el ? (el as HTMLElement).innerText : null;
});

/**
 * Private academic corpora are counted in aggregate on the Track 1 sample and must never be
 * named inside it. (Other pages legitimately describe the public repo's directory layout, so
 * this invariant is scoped to the Track 1 section rather than the whole DOM.)
 */
export const noPrivateCorpusMarkersInPublicDom = always(
  () => !/leabharlann|ollscoil|zotero/i.test(track1Block.current),
);

/**
 * Whenever the Track 2 block renders it must be unmistakably labelled as a preview.
 */
export const track2PreviewAlwaysLabelled = always(() => {
  const t = track2Block.current;
  return t === null || /PREVIEW\s+—\s+NOT YET RUN/.test(t);
});

/**
 * Track 2 has not run: no numeric CER / WER / fada-recall value may be rendered.
 */
export const noFabricatedHtrMetrics = always(
  () => !/\b(CER|WER)\b\s*[:=]?\s*\d/i.test(bodyText.current),
);
