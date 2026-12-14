import { always, eventually, now } from "@antithesishq/bombadil";
import { extract } from "@antithesishq/bombadil/browser";

const currentPathname = extract((state) => state.window.location.pathname ?? "/");

const isBusySpinnerVisible = extract((state) => {
  const busy = state.document.querySelector('[aria-busy="true"], [data-loading="true"]');
  return busy !== null;
});

const hasRawI18nLeak = extract((state) => {
  const text = state.document.body?.innerText ?? "";
  return /\b(?:i18n:[a-z0-9_.-]+|MISSING_TRANSLATION)\b/.test(text);
});

/**
 * Any route transition that enters a loading/busy state must eventually settle
 * within 10 seconds instead of wedging in an infinite spinner.
 */
export const routesSettleCleanly = always(() =>
  now(() => currentPathname.current.length > 0 && isBusySpinnerVisible.current).implies(
    eventually(() => !isBusySpinnerVisible.current).within(10, "seconds"),
  ),
);

/**
 * Bilingual EN/GA UI must never leak raw i18n keys or missing-translation sentinels.
 */
export const noRawI18nKeys = always(() => !hasRawI18nLeak.current);
