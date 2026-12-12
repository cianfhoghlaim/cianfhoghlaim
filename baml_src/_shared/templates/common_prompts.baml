// Reusable BAML template_string fragments shared across British Isles & Celtic
// extraction functions (BAML 0.226+).

template_string BilingualInstruction(lang: string) #"
  {% if lang == "ga" %}
  Respond in Irish (Gaeilge) using Caighdeán Oifigiúil spelling and terminology.
  {% elif lang == "en_and_ga" %}
  Provide parallel bilingual output in both English and Irish (Gaeilge).
  {% else %}
  Respond in clear, standard British/Irish English.
  {% endif %}
"#

template_string StrictCitationRules() #"
  Ground every extracted field strictly in the supplied source material.
  Never fabricate syllabus codes, statutory references, or bibliographic citations.
  Use null or an empty list whenever a field is absent from the source text.
"#
