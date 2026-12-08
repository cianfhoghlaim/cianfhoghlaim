/**
 * Hono API barrel & combined router for BIEP v3 — mounts all 5 jurisdiction endpoints.
 */

import { Hono } from "hono";

import crown from "./crown";
import england from "./england";
import ireland from "./ireland";
import registry from "./registry";
import sct_wls_ni from "./sct_wls_ni";

export { crown, england, ireland, registry, sct_wls_ni };

export const biepV3Router = new Hono()
  .route("/", ireland)
  .route("/", england)
  .route("/", sct_wls_ni)
  .route("/", crown)
  .route("/", registry);

export default biepV3Router;
