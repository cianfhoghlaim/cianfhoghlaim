import { Hono } from "hono";
import imageGeneration from "./image-generation";
import copilotkitRegistry from "./registry";
import welshVernacularApp from "./vernacular/welsh";
import scottishGaelicVernacularApp from "./vernacular/scottish_gaelic";
import bretonVernacularApp from "./vernacular/breton";
import cornishVernacularApp from "./vernacular/cornish";
import manxVernacularApp from "./vernacular/manx";
import jerseyFrenchVernacularApp from "./vernacular/jersey_french";
import guernseyFrenchVernacularApp from "./vernacular/guernsey_french";
import ulsterScotsVernacularApp from "./vernacular/ulster_scots";
import lc_accounting_App from "./lc/accounting";
import lc_art_App from "./lc/art";
import lc_biology_App from "./lc/biology";
import lc_business_App from "./lc/business";
import lc_chemistry_App from "./lc/chemistry";
import lc_computerScience_App from "./lc/computer_science";
import lc_english_App from "./lc/english";
import lc_french_App from "./lc/french";
import lc_gaeilge_App from "./lc/gaeilge";
import lc_geography_App from "./lc/geography";
import lc_history_App from "./lc/history";
import lc_mathematics_App from "./lc/mathematics";
import lc_music_App from "./lc/music";
import lc_physics_App from "./lc/physics";
import jc_business_App from "./jc/business";
import jc_english_App from "./jc/english";
import jc_french_App from "./jc/french";
import jc_gaeilge_App from "./jc/gaeilge";
import jc_geography_App from "./jc/geography";
import jc_history_App from "./jc/history";
import jc_mathematics_App from "./jc/mathematics";
import jc_science_App from "./jc/science";
import gcse_biology_App from "./gcse/biology";
import gcse_chemistry_App from "./gcse/chemistry";
import gcse_englishLanguage_App from "./gcse/english_language";
import gcse_englishLiterature_App from "./gcse/english_literature";
import gcse_geography_App from "./gcse/geography";
import gcse_history_App from "./gcse/history";
import gcse_mathematics_App from "./gcse/mathematics";
import gcse_modernForeignLanguages_App from "./gcse/modern_foreign_languages";
import gcse_physics_App from "./gcse/physics";
import aLevel_biology_App from "./a-level/biology";
import aLevel_business_App from "./a-level/business";
import aLevel_chemistry_App from "./a-level/chemistry";
import aLevel_economics_App from "./a-level/economics";
import aLevel_englishLanguage_App from "./a-level/english_language";
import aLevel_englishLiterature_App from "./a-level/english_literature";
import aLevel_furtherMathematics_App from "./a-level/further_mathematics";
import aLevel_geography_App from "./a-level/geography";
import aLevel_history_App from "./a-level/history";
import aLevel_mathematics_App from "./a-level/mathematics";
import aLevel_modernForeignLanguages_App from "./a-level/modern_foreign_languages";
import aLevel_physics_App from "./a-level/physics";
import aLevel_politics_App from "./a-level/politics";
import aLevel_psychology_App from "./a-level/psychology";
import aLevel_sociology_App from "./a-level/sociology";

export const copilotkitRouter = new Hono()
  .get("/health", (c) => c.json({ status: "ok", mounted_subjects: 46, vernaculars: 8 }))
  .post("/", async (c) => {
    const body = await c.req.json().catch(() => ({}));
    return c.json({ status: "ok", runtime: "cianfhoghlaim-copilotkit", agents: ["cianfhoghlaim"], received: Boolean(body) });
  })
  .route("/image-gen", imageGeneration)
  .route("/registry", copilotkitRegistry)
  .route("/vernacular/welsh", welshVernacularApp)
  .route("/vernacular/scottish_gaelic", scottishGaelicVernacularApp)
  .route("/vernacular/breton", bretonVernacularApp)
  .route("/vernacular/cornish", cornishVernacularApp)
  .route("/vernacular/manx", manxVernacularApp)
  .route("/vernacular/jersey_french", jerseyFrenchVernacularApp)
  .route("/vernacular/guernsey_french", guernseyFrenchVernacularApp)
  .route("/vernacular/ulster_scots", ulsterScotsVernacularApp)
  .route("/lc/accounting", lc_accounting_App)
  .route("/lc/art", lc_art_App)
  .route("/lc/biology", lc_biology_App)
  .route("/lc/business", lc_business_App)
  .route("/lc/chemistry", lc_chemistry_App)
  .route("/lc/computer_science", lc_computerScience_App)
  .route("/lc/english", lc_english_App)
  .route("/lc/french", lc_french_App)
  .route("/lc/gaeilge", lc_gaeilge_App)
  .route("/lc/geography", lc_geography_App)
  .route("/lc/history", lc_history_App)
  .route("/lc/mathematics", lc_mathematics_App)
  .route("/lc/music", lc_music_App)
  .route("/lc/physics", lc_physics_App)
  .route("/jc/business", jc_business_App)
  .route("/jc/english", jc_english_App)
  .route("/jc/french", jc_french_App)
  .route("/jc/gaeilge", jc_gaeilge_App)
  .route("/jc/geography", jc_geography_App)
  .route("/jc/history", jc_history_App)
  .route("/jc/mathematics", jc_mathematics_App)
  .route("/jc/science", jc_science_App)
  .route("/gcse/biology", gcse_biology_App)
  .route("/gcse/chemistry", gcse_chemistry_App)
  .route("/gcse/english_language", gcse_englishLanguage_App)
  .route("/gcse/english_literature", gcse_englishLiterature_App)
  .route("/gcse/geography", gcse_geography_App)
  .route("/gcse/history", gcse_history_App)
  .route("/gcse/mathematics", gcse_mathematics_App)
  .route("/gcse/modern_foreign_languages", gcse_modernForeignLanguages_App)
  .route("/gcse/physics", gcse_physics_App)
  .route("/a-level/biology", aLevel_biology_App)
  .route("/a-level/business", aLevel_business_App)
  .route("/a-level/chemistry", aLevel_chemistry_App)
  .route("/a-level/economics", aLevel_economics_App)
  .route("/a-level/english_language", aLevel_englishLanguage_App)
  .route("/a-level/english_literature", aLevel_englishLiterature_App)
  .route("/a-level/further_mathematics", aLevel_furtherMathematics_App)
  .route("/a-level/geography", aLevel_geography_App)
  .route("/a-level/history", aLevel_history_App)
  .route("/a-level/mathematics", aLevel_mathematics_App)
  .route("/a-level/modern_foreign_languages", aLevel_modernForeignLanguages_App)
  .route("/a-level/physics", aLevel_physics_App)
  .route("/a-level/politics", aLevel_politics_App)
  .route("/a-level/psychology", aLevel_psychology_App)
  .route("/a-level/sociology", aLevel_sociology_App)
;

export default copilotkitRouter;
