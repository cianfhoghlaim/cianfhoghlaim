/**
 * Canonical Antithesis Bombadil property-based UI test suite for @cianfhoghlaim/cianfhoghlaim-nua.
 *
 * Run locally (reproducible):
 *   mise run web:verify:bombadil
 *
 * Run against Pangolin-tunneled edge:
 *   mise run web:verify:pangolin
 *
 * Replay a saved failure trace:
 *   bunx bombadil browser test --reproduce stedding/verify-reports/bombadil/latest.bin http://127.0.0.1:3087
 */

export { defaultActions } from "@antithesishq/bombadil/browser/defaults";

export {
  boundedDomNodes,
  noHttpErrorCodes,
  noJsonSyntaxErrorsInUi,
  noReactErrorBoundary,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
  rootMountedAndTitled,
  zeroVaultMarkersInPublicDom,
} from "./invariants/core.ts";

export {
  noRawI18nKeys,
  routesSettleCleanly,
} from "./invariants/routing-and-bilingual.ts";

export {
  noFabricatedHtrMetrics,
  noPrivateCorpusMarkersInPublicDom,
  track2PreviewAlwaysLabelled,
} from "./invariants/track-sections.ts";
