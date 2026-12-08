/**
 * BIEP v2 API barrel & combined router — mounts `lc`, `jc`, and `england`.
 */

import { Hono } from "hono";

import england from "./england";
import jc from "./jc";
import lc from "./lc";

export { england, jc, lc };

export const biepV2Router = new Hono()
  .route("/", lc)
  .route("/", jc)
  .route("/", england);

export default biepV2Router;
