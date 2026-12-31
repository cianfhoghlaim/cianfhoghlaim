"""Equal-Weight Multi-Party Electoral NLP Theme Discovery Engine.

Ensures mathematically fair representation across Executive and Opposition parties
(weight w_p = 1/K per party) so ministerial press-release volume never overshadows
smaller Opposition or non-Executive parties.

Computes:
  - Equal-weighted cross-party theme salience (%) across 8 canonical policy domains.
  - Monroe–Colaresi–Quinn informative Dirichlet prior log-odds z-scores per party.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

TOKEN_RE = re.compile(r"[a-z]{3,}")
STOPWORDS = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "have", "has",
    "had", "not", "but", "our", "you", "your", "all", "will", "more", "out", "who",
    "one", "new", "their", "they", "been", "into", "over", "its", "about", "would",
    "can", "his", "her", "were", "just", "now", "when", "also", "what", "very",
    "follow", "linkedin", "facebook", "twitter", "instagram", "donate", "volunteer",
    "fund", "privacy", "cookie", "accessibility", "click", "read", "home", "contact",
})


def _tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def compute_equal_weight_themes(
    party_texts: dict[str, list[dict[str, str]]],
    *,
    domains: tuple[str, ...],
) -> dict[str, Any]:
    """Compute equal-weighted (1/K per party) theme salience & Dirichlet log-odds distinctive terms.

    Args:
        party_texts: mapping ``party_id -> [{"domain": ..., "text": ...}, ...]``
        domains: ordered canonical policy domains.
    """
    parties = sorted(party_texts.keys())
    k = len(parties)
    if k == 0:
        return {"party_count": 0, "equal_weight_per_party": 0.0, "themes": [], "distinctive_terms": {}}

    equal_weight = 1.0 / k
    per_party_domain_share: dict[str, dict[str, float]] = {}
    corpus_tokens: Counter[str] = Counter()
    party_tokens: dict[str, Counter[str]] = {}

    for pid in parties:
        items = party_texts[pid]
        dom_counts: Counter[str] = Counter()
        tok_counts: Counter[str] = Counter()
        for it in items:
            dom = str(it.get("domain") or "public_services_policing")
            dom_counts[dom] += 1
            toks = _tokenize(str(it.get("text") or ""))
            tok_counts.update(toks)
            corpus_tokens.update(toks)
        total_items = max(1, sum(dom_counts.values()))
        per_party_domain_share[pid] = {d: dom_counts.get(d, 0) / total_items for d in domains}
        party_tokens[pid] = tok_counts

    # Equal-weighted cross-party theme salience
    themes = []
    for d in domains:
        salience = sum(equal_weight * per_party_domain_share[pid][d] for pid in parties)
        party_shares_pct = {pid: round(per_party_domain_share[pid][d] * 100, 1) for pid in parties}
        themes.append({
            "domain": d,
            "equal_weighted_salience_pct": round(salience * 100, 1),
            "party_shares_pct": party_shares_pct,
            "parties_active": sum(1 for pid in parties if per_party_domain_share[pid][d] > 0),
        })
    themes.sort(key=lambda t: t["equal_weighted_salience_pct"], reverse=True)

    # Monroe–Colaresi–Quinn informative Dirichlet prior log-odds z-scores
    alpha_0 = max(1.0, float(sum(corpus_tokens.values())))
    distinctive_terms: dict[str, list[dict[str, Any]]] = {}
    for pid in parties:
        n_p = float(sum(party_tokens[pid].values()))
        n_other = float(alpha_0 - n_p)
        scored: list[tuple[str, float]] = []
        for term, y_p in party_tokens[pid].items():
            if y_p < 1:
                continue
            alpha_w = float(corpus_tokens[term])
            y_other = max(0.0, alpha_w - y_p)
            num_p = y_p + alpha_w
            den_p = max(1.0, n_p + alpha_0 - y_p - alpha_w)
            num_o = y_other + alpha_w
            den_o = max(1.0, n_other + alpha_0 - y_other - alpha_w)
            delta = math.log(num_p / den_p) - math.log(num_o / den_o)
            var = (1.0 / num_p) + (1.0 / num_o)
            z = delta / math.sqrt(var)
            scored.append((term, round(z, 2)))
        scored.sort(key=lambda kv: kv[1], reverse=True)
        distinctive_terms[pid] = [{"term": t, "z_score": z} for t, z in scored[:8]]

    return {
        "party_count": k,
        "equal_weight_per_party": round(equal_weight, 4),
        "themes": themes,
        "distinctive_terms": distinctive_terms,
    }


__all__ = ["compute_equal_weight_themes"]
