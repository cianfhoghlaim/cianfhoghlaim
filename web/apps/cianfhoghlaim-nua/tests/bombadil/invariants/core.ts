import { always, eventually } from "@antithesishq/bombadil";
import { extract } from "@antithesishq/bombadil/browser";

export {
  noHttpErrorCodes,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
} from "@antithesishq/bombadil/browser/defaults";

const documentTitle = extract((state) => state.document.title ?? "");

const bodyTextLength = extract(
  (state) => (state.document.body?.innerText ?? "").trim().length,
);

const hasErrorBoundaryText = extract((state) => {
  const text = state.document.body?.innerText ?? "";
  return (
    text.includes("Something went wrong") ||
    text.includes("Unhandled Runtime Error") ||
    text.includes("Application error: a client-side exception")
  );
});

const domNodeCount = extract((state) => state.resources.dom_nodes);

const hasJsonFallthroughError = extract((state) => {
  const text = state.document.body?.innerText ?? "";
  return (
    text.includes("Unexpected token '<'") ||
    text.includes("is not valid JSON") ||
    text.includes("SyntaxError: JSON")
  );
});

const hasPrivateVaultLeak = extract((state) => {
  const text = state.document.body?.innerText ?? "";
  return (
    text.includes("BEGIN OPENSSH PRIVATE KEY") ||
    text.includes("BEGIN RSA PRIVATE KEY") ||
    /cfut_[A-Za-z0-9_-]{16,}/.test(text)
  );
});

/**
 * The app must hydrate into a non-empty document with a non-blank <title>
 * within 10 seconds of any navigation or reload.
 */
export const rootMountedAndTitled = always(() =>
  eventually(
    () => documentTitle.current.trim().length > 0 && bodyTextLength.current > 0,
  ).within(10, "seconds"),
);

/**
 * React / TanStack Start error boundaries must never surface during exploration.
 */
export const noReactErrorBoundary = always(() => !hasErrorBoundaryText.current);

/**
 * Public edge & staging API calls must never fall through to SPA HTML causing JSON parse errors.
 */
export const noJsonSyntaxErrorsInUi = always(() => !hasJsonFallthroughError.current);

/**
 * Private keys or secret tokens must never leak into rendered DOM text.
 */
export const zeroVaultMarkersInPublicDom = always(() => !hasPrivateVaultLeak.current);

/**
 * Guard against runaway DOM node / memory leaks during autonomous exploration.
 * (CDP `dom_nodes` includes detached nodes awaiting GC across rapid reloads.)
 */
export const boundedDomNodes = always(() => domNodeCount.current < 100_000);
