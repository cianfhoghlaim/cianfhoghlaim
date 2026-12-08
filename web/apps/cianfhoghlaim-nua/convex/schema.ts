/**
 * Convex schema for the consolidated cianfhoghlaim-nua app.
 *
 * Re-exports the canonical 14-table schema from `@cianfhoghlaim/db/convex/schema`
 * and composes the 8 LC per-subject tables + 5 British Isles jurisdiction spec tables.
 */

import {
  agents,
  audio_segments,
  formative_attempts,
  knowledge_graph_nodes,
  messages,
  ncce_learning_graphs,
  oral_study_plans,
  quest_packs,
  runs,
  study_plans,
  subject_caches,
  threads,
  users,
  vernacular_documents,
} from "@cianfhoghlaim/db/convex/schema";
import { defineSchema } from "convex/server";

import {
  england_subject_specs,
  isle_of_man_subject_specs,
  northern_ireland_subject_specs,
  scotland_subject_specs,
  wales_subject_specs,
} from "./jurisdictions";
import {
  accounting,
  applied_mathematics,
  art,
  business,
  french,
  history,
  music,
  physics,
} from "./lc";

export {
  agents,
  audio_segments,
  formative_attempts,
  knowledge_graph_nodes,
  messages,
  ncce_learning_graphs,
  oral_study_plans,
  quest_packs,
  runs,
  study_plans,
  subject_caches,
  threads,
  users,
  vernacular_documents,
  accounting,
  business,
  french,
  history,
  art,
  music,
  applied_mathematics,
  physics,
  england_subject_specs,
  wales_subject_specs,
  scotland_subject_specs,
  northern_ireland_subject_specs,
  isle_of_man_subject_specs,
};

export default defineSchema({
  users,
  agents,
  threads,
  runs,
  messages,
  knowledge_graph_nodes,
  subject_caches,
  ncce_learning_graphs,
  study_plans,
  quest_packs,
  oral_study_plans,
  formative_attempts,
  audio_segments,
  vernacular_documents,
  accounting,
  business,
  french,
  history,
  art,
  music,
  applied_mathematics,
  physics,
  england_subject_specs,
  wales_subject_specs,
  scotland_subject_specs,
  northern_ireland_subject_specs,
  isle_of_man_subject_specs,
});
