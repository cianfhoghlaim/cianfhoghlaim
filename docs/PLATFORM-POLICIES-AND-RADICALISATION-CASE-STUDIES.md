# 7-Platform Official Policy Pipeline & Deep-Research Radicalisation Case-Study Tangents

> **Open Backend Guide (`cianfhoghlaim`)**: Everything documented here runs on the **open data-engineering substrate** of `cianfhoghlaim` (`dlt` → `DuckLake`/`DuckDB` → `Pydantic v2 + @structured_extractor` → `CocoIndex 1.4` / `LanceDB` hybrid RRF → `Códeolas` diff tracking → `Marimo` reactive workbench) and is **usable by anyone** — academic & OSINT researchers, Trust & Safety analysts, educators, civil-rights advocates, journalists, and citizens.
>
> **Zero-PII & Read-Only Corpus Law**: All four case-study tangents below are **strictly synthetic, anonymized hypothetical scenarios** (`"Subject A"`, synthetic UIDs, synthetic OHLCV series) grounded conceptually in the read-only `leabharlann/gemini_deep_research/` research corpus. No private identifiers or `./stedding/` vault artifacts are ever stored in or egressed by these pipelines.

---

## 1. Quick Start — Running the Open Backend Yourself

Anyone cloning `cianfhoghlaim` can materialise the 7-platform official policy dataset offline (`USE_LOCAL_SCRAPES=true` by default, zero API keys required), inspect upstream policy drift via `codeolas`, query the structured disclosure matrix in DuckDB SQL, and run all four paid-researcher hypothetical case-study tangents interactively:

```bash
# 1. Validate the Códeolas 7-platform official policy catalog (22 official endpoints)
uv run codeolas validate

# 2. Materialise the offline-first 7-platform DLT source into local DuckDB / DuckLake
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.cli run-pipeline --source platform_official_policies

# 3. Launch the interactive Marimo case-study & SQL workbench
uv run python -m notebooks.cli edit 27_platform_policies_and_radicalisation_tangents

# 4. Run the deterministic paid-researcher case-study suite from Python
uv run python -c "
from meaisinfhoghlaim.nlp.radicalisation_case_studies import run_all_four_reference_tangents
import json
print(json.dumps(run_all_four_reference_tangents(), indent=2))
"
```

---

## 2. Seven-Platform Public Policy, E2EE, Cloud-Backup & Disclosure Matrix

Understanding online radicalisation funnels, market-manipulation servers, and vigilante defamation requires distinguishing **what a platform prohibits on paper**, **what its servers actually retain in cleartext**, **where end-to-end encryption (E2EE) or cloud backups change key custody**, and **what happens when a victim or researcher files a notice**.

| Platform | EU / EEA Legal Controller | US / Global Legal Controller | Default Wire E2EE Scope | Cloud-Backup / Key-Custody Exception | Server-Retained Cleartext Metadata | Group-Graph Server Visibility | User-Notice / Gag-Order (`NDO`) Default | Preservation Window | Blocked-Victim & EU DSA / UK OSA Escalation Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Discord** (`discord`) | `Discord Netherlands BV` (Amsterdam, NL) | `Discord Inc.` (San Francisco, CA, US) | **No** for standard text channels & DMs (TLS in transit; DAVE E2EE applies to audio/video media streams, not persistent text history). | Persistent text logs, attachments, role assignments, and server audit logs are stored on Discord servers unless deleted. | 17–19 digit immutable **Snowflake UID**, email, phone (if verified), IP login history, guild/channel IDs, role hierarchy, billing metadata. | **Full** (`guild` membership, role tiers, invite creator UIDs, channel permissions). | **Notifies user by default** upon legal process or ToS action unless a valid judicial Non-Disclosure Order (`NDO`) is attached. | `90 days` (extendable). | Public DSA / Trust & Safety web form accepts Snowflake message/channel/guild URLs even if user was kicked or blocked. |
| **Meta / Facebook** (`meta_facebook`) | `Meta Platforms Ireland Ltd.` (Dublin, IE) | `Meta Platforms, Inc.` (Menlo Park, CA, US) | **No** for Facebook Groups, Pages, Feeds & Comments; **Yes** by default for 1:1 personal Messenger threads (Labyrinth protocol). | Facebook Groups, Pages, public/closed posts, admin logs, and comment threads reside on Meta servers; Messenger E2EE backups use user PIN/HSM. | Immutable numeric **FBID**, registration email/phone, IP/session logs, Group admin/moderator roster, Page creation & role history, ad billing. | **Full** (Group membership lists, admin/mod actions, invite chains, block edges). | Policy notifies users absent a binding judicial `NDO` or statutory non-disclosure prohibition / child-safety exception. | `90 days` via LEORS. | **Dark-pattern risk**: generic in-app "Other" reports frequently auto-close; use **EU DSA Art. 16 / Defamation & Unlawful Content web notice** (`Meta Platforms Ireland Ltd.`) with third-party permalink when blocked. |
| **Instagram** (`instagram`) | `Meta Platforms Ireland Ltd.` (Dublin, IE) | `Meta Platforms, Inc.` (Menlo Park, CA, US) | **No** for Reels, Posts, Stories, Broadcast Channels & standard DMs (opt-in vanish/E2EE threads only). | Standard DM history, Story archives, Broadcast Channel posts, and account linkage (`Accounts Center`) are server-accessible under valid order. | Immutable numeric **IG User ID**, linked FBID, email/phone, IP & device logs, Close-Friends / Broadcast lists, comment/block timestamps. | **Full** (group DMs, Broadcast Channel subscribers, follower/block graph). | Same Meta policy: notifies user absent valid `NDO` or statutory life-safety exception. | `90 days` via LEORS. | Unauthenticated Help Center **Defamation / Harassment / Impersonation web forms** bypass in-app profile blocking that hides the `@handle` from the victim. |
| **Telegram** (`telegram`) | `EDSR` (Brussels, BE — EU DSA / e-Evidence legal representative) | `Telegram FZ-LLC` (Dubai, UAE) / `Telegram Messenger Inc.` (BVI; **no UK–US DAA COPO route**) | **No** for Public Channels, 200k Supergroups, Bots & default Cloud Chats (MTProto server-client encryption); **Yes** *only* for 1:1 device-bound **Secret Chats**. | Cloud Chats, Supergroups, and Channels are stored across Telegram data centers and synced across devices; Secret Chats never touch cloud backup. | Numeric **Telegram User ID**, registered phone number, IP address history (§8.3 Privacy Policy), public `@username` & channel admin IDs. | **High for Channels/Supergroups**; zero server content for 1:1 Secret Chats. | Historically minimal; §8.3 Privacy Policy permits IP & phone disclosure on valid judicial order for serious crime. | `90 days` (EU e-Evidence EPO via EDSR). | `abuse@telegram.org`, `@notoscam`, EU DSA illegal-content portal via EDSR; high mirror-channel migration velocity requires numeric channel ID tracking. |
| **Signal** (`signal`) | None (no EU establishment) | `Signal Technology Foundation` / `Signal Messenger, LLC` (Mountain View, CA, US) | **100% Yes** across all 1:1 chats, group chats, voice/video calls, stories, and profiles (`Signal Protocol` + `Sealed Sender` + `PQXDH`). | **Zero cloud key custody**: local encrypted backups require user-held 30-digit passphrase / SVR enclave; Signal servers hold zero message or group tables. | **Only two fields**: **(1)** Unix timestamp of account creation, and **(2)** date of last connection to Signal service (`signal.org/bigbrother/`). | **Zero** (group state is maintained client-side via anonymous zero-knowledge group credentials). | Publishes subpoenas/orders whenever legally permitted (`signal.org/bigbrother/`); attaches `NDO` challenges where overbroad. | N/A beyond the 2 minimal account timestamps. | Client-side message reporting voluntarily forwards specific reported messages from the *recipient's* device; otherwise evidentiary recovery requires lawful physical device examination. |
| **WhatsApp** (`whatsapp`) | `WhatsApp Ireland Limited` (Dublin, IE) | `WhatsApp LLC` (Menlo Park, CA, US) | **100% Yes** for message bodies, voice notes, calls, and media in transit (`Signal Protocol`; cleared from servers upon delivery). | **Critical backup split**: If user backs up to Google Drive / iCloud **without** WhatsApp E2EE Backup enabled, cloud host may hold cleartext/recoverable backup; if WhatsApp E2EE Backup (64-digit key/passkey) is on, neither WhatsApp nor cloud host can decrypt. | E.164 phone number, device info, IP connection logs, **unencrypted group-membership lists** (admins & participants), profile/about strings, block counts. | **Full membership metadata** (who is in which group & who is admin), **zero message body content** on WhatsApp servers. | Notifies user absent valid `NDO` or statutory emergency/child-exploitation prohibition. | `90 days` (metadata & undelivered queue). | In-app "Report" forwards the **last 5 messages** decrypted from the *reporter's* client directly to WhatsApp Trust & Safety; EU DSA notices route to `WhatsApp Ireland Limited`. |
| **Apple iMessage** (`apple_imessage`) | `Apple Distribution International Ltd.` (Cork, IE) | `Apple Inc.` (Cupertino, CA, US) | **100% Yes** in wire transit between Apple devices (`PQ3` post-quantum E2EE + `Contact Key Verification`). | **Critical iCloud ADP split**: If user enables *iCloud Backup* or *Messages in iCloud* **without** **Advanced Data Protection (ADP)**, Apple escrows recovery keys and **can** produce iMessage backups under valid judicial warrant. If **ADP is enabled**, Apple holds **zero** keys. | Apple Account (Apple ID) subscriber details, APNs push-notification session/IP logs (short rolling window, ~25–30 days), iMessage capability lookup timestamps (zero content). | **Minimal on wire** (IDS public-key directory lookups); full thread graph only inside non-ADP iCloud Backup or physical device. | Apple notifies customers when their Apple Account data is sought unless prohibited by valid court `NDO` or clear life-safety emergency. | `90 days` (once preserved; raw APNs lookup logs expire in ~25–30 days if unpreserved). | Client-side "Report Junk" on unsolicited messages; lawful parental supervision runs transparently via **Family Sharing / Screen Time** (distinct from covert third-party network interception). |

---

## 3. Four Deep-Research Hypothetical Case-Study Tangents (Paid-Researcher Perspective)

Each tangent below adopts the workflow of a **commissioned researcher, forensic data scientist, Trust & Safety investigator, or civil-rights analyst** using the open `cianfhoghlaim` backend (`dlt_sources.platform_policies`, `meaisinfhoghlaim.nlp.radicalisation_case_studies`, `DuckDB`, `LanceDB`, and `Marimo`) on synthetic data.

---

### Tangent 1 — Coercive / Radical Parenting Networks, Covert Shared-Router Filtering & Conversion-Therapy Coercion

#### Background & Distinction from Benign Parental Controls or AI Moral Panics
Public commentary frequently conflates three completely different phenomena:
1. **Transparent, lawful OS parental supervision for young children** — e.g., Apple **Family Sharing / Screen Time** or router-level Malware/CSAM family DNS disclosed openly within a household to protect young minors.
2. **Profitable "AI-will-destroy-the-world" moral hysteria** — commercial fearmongering that distracts policymakers from long-standing offline and social-media coercive abuse.
3. **Coercive Radical Parenting Networks** *(documented in `leabharlann/gemini_deep_research/law/parental_rights_group_tactics_analysis.pdf`)* — coordinated online communities that weaponize and invert the legal term *"safeguarding"* (shifting the beneficiary from the child as an independent rights-holder under the **UNCRC** to absolute proprietary parental dominance).

In this hypothetical case study, a paid safeguarding & digital-rights researcher investigates an online funnel beginning in sanitized Facebook *"local mum / community safeguarding"* groups, migrating recruits into localized **WhatsApp** groups, and culminating in closed **Telegram / Discord** channels where members:
- Trade step-by-step guides on **covertly installing unauthorised DNS-hijacking / TLS-MITM / search-keyword filters on a shared household or multi-occupant router without informing other household residents** (including older youths or co-tenants) to harvest search queries for help resources, LGBTQ+ support lines, or safeguarding charities; and
- Coordinate **coercive conversion-therapy / identity-suppression tactics** and collective harassment against local school SPHE / RSE / KCSIE safeguarding leads.

#### How the Paid Researcher Uses the Open Repository Backend
1. **Policy & Evidentiary Gap Join (`DuckDB` over `platform_disclosure_matrix`)**:
   - Queries `platform_disclosure_matrix` to prove why platform-side keyword moderation catches less than Stage-2/3 activity: Facebook public recruitment groups use sanitized *"protecting childhood"* phrasing, while tactical router-interception and conversion-coercion guides move into **WhatsApp** (where `WhatsApp Ireland Limited` sees *group membership graphs* and admin phone numbers, **not** E2EE message bodies) and **Telegram/Discord** (where cloud logs persist unless Secret Chats are used).
2. **Statutory & Technical Classification (`analyze_coercive_parenting_router_and_funnel_case`)**:
   - Separates benign OS parental controls (`apple_screen_time_transparent = True`) from covert shared-router interception (`covert_shared_router_filter = True`, `all_network_users_notified = False`), flagging potential engagement of:
     - **UK**: *Computer Misuse Act 1990* ss.1–3, *Investigatory Powers Act 2016* s.3 (unlawful interception on a private telecommunication system without lawful authority/consent), *Domestic Abuse Act 2021* (tech-facilitated coercive control), and *Keeping Children Safe in Education (KCSIE 2026)*.
     - **Northern Ireland**: *Domestic Abuse and Civil Proceedings Act (Northern Ireland) 2021* (coercive control offence including household family members) + UNCRC / CEDAW RSE safeguarding standards.
     - **Republic of Ireland**: *Criminal Justice (Offences Relating to Information Systems) Act 2017* ss.2–5, *Domestic Violence Act 2018* s.39, *Online Safety and Media Regulation Act 2022* (`Coimisiún na Meán`), and NCCA *SPHE* safeguarding frameworks.
3. **Two-Stage Group-Topology Bystander Protection**:
   - Stratifies synthetic cross-platform group graphs so inner-ring tactic authors and multi-group relay admins (`centrality_score >= 2.5`) are separated from passive outer-ring parents who joined over benign school nostalgia (e.g., cursive handwriting or screen-time debates).

---

### Tangent 2 — Cryptocurrency "Two-Server" Statistical Exit-Liquidity Manipulation & Sanitized Extremist Propaganda

#### Background: The "Two-Room / Two-Server" Architecture
Grounded in `leabharlann/gemini_deep_research/politics/crypto_group_investigation_and_takedown.pdf` and `radicalization_manipulation_and_prevention_strategies.pdf`, the most damaging day-to-day reality of cryptocurrency radicalisation networks is **severe statistical financial extraction** fused with **keyword-sanitized extremist propaganda**:

1. **The Public/Outer "Main Group" Illusion**: Retail recruits—drawn from public forums (such as `r/WallStreetBets`-adjacent speculative threads, X cashtag feeds, or 250,000-member Discord/Telegram servers)—are explicitly told *"you are in the main insider community."* At a coordinated timestamp $t_{\text{signal}}$, persuasive posts appear telling them a thinly traded token is *"the best way to make money right now."*
2. **The Hidden Inner-Circle Coordination Server**: In reality, a **completely separate private Discord server (locked VIP voice channels / tiered roles)** or **Telegram Secret Chat** holds a binding schedule of target quantities that inner-circle wallets **must accumulate before $t_{\text{signal}}$ and liquidate into retail buy pressure by deadline $t_{\text{deadline}}$** (*"whisper and snicker"* exit-liquidity extraction).
3. **Post-Dump Sanitized Propaganda**: When the token collapses, admins deflect blame away from their own wallet dumps onto *"globalist cabals"* or explicitly antisemitic/white-supremacist tropes—using **keyword-sanitized Nazi propaganda** where obvious slurs are scrubbed to evade Discord/Telegram automated classifiers while complex pseudoscientific / revisionist arguments remain intact.

#### How the Paid Researcher Uses the Open Repository Backend
1. **Cross-Joining Public OHLCV Ticks with Two-Server Timestamp Windows (`detect_two_server_exit_liquidity_manipulation`)**:
   - Computes four deterministic forensic metrics over any candidate token + message-timestamp dataset:
     - **Pre-Signal Accumulation Ratio**: Share of inner-circle wallet net buys occurring in $[t_{\text{signal}} - \Delta_{\text{accum}},\, t_{\text{signal}})$ prior to any public mention.
     - **Abnormal Pre-Announcement Volume Z-Score**:
       $$Z_{\text{pre}} = \frac{V_{\text{pre}} - \mu_{\text{baseline}}}{\sigma_{\text{baseline}}}$$
       detecting statistically anomalous volume leakage before the outer group is told to buy.
     - **Exit-Liquidity Divergence Index**: Measures directional opposition between inner-circle net sells and outer-group retail net buys during $[t_{\text{signal}},\, t_{\text{deadline}}]$.
     - **Sanitized-Propaganda Lexical-Scrubbing Score**: Flags high structural density of zero-sum cabal / biological-hierarchy / post-dump scapegoating constructs when overt slur tokens are `0`.
2. **Platform Policy & Retention Contrast (`Discord` vs `Telegram`)**:
   - Queries `platform_policy_documents` via DuckDB / LanceDB RRF to contrast **Discord** (persistent unencrypted text-channel Snowflake logs + role-assignment audit trails under `Discord Netherlands BV`, *provided* a 90-day preservation hold & `NDO` prevent server-wipe tip-off) against **Telegram** (persistent public supergroup broadcast logs vs zero-server-copy E2EE Secret Chats used by inner-circle admins).

---

### Tangent 3 — Manosphere High-Control Grooming Networks & Digital-to-Physical Spillover

#### Background
Grounded in `radicalization_manipulation_and_prevention_strategies.pdf` and `investigating_radicalization_and_venues.pdf`, high-control Manosphere ecosystems (*The Real World* / *War Room*-style affiliate pyramids) combine:
- **Gamified Discord Role Hierarchies** (`General Infantry` → `VIP` → locked audio VCs) and affiliate-commission flooding across Instagram Reels / TikTok / X;
- **Ideological Coercive Control ("Protection Through Control" & the "Loverboy" 3-Phase Script: Love-Bombing → Isolation → Exploitation)**; and
- **Physical Leisure-Economy Spillover**, where rehearsed digital grooming scripts transition into high-sensory, low-inhibition 18+ nightlife/arcade venues, contributing directly to the UK & Northern Ireland Violence Against Women and Girls (VAWG) safeguarding crisis.

#### How the Paid Researcher Uses the Open Repository Backend
- Runs `analyze_manosphere_high_control_funnel()` combined with LanceDB hybrid search over `platform_policy_chunks` to map how affiliate recruitment, off-platform hate/trafficking coordination, and voice-channel complicity engage **Discord Community Guidelines**, **Instagram/Meta Human Exploitation & Bullying policies**, **UK Online Safety Act 2023** (Ofcom Priority Offences & senior-manager CSEA/safety enforcement duties), and **Ireland's Coimisiún na Meán Online Safety Code / EU DSA systemic-risk audits**.

---

### Tangent 4 — Northern Ireland Vigilante "Child Predator Hunter" False-Accusation & Stonewall-and-Block Pattern

#### Background: The Hypothetical `"Subject A"` Scenario (Zero-PII)
False accusations of child-harm represent one of the most lethal forms of **stochastic incitement** online (*DARVO* + plausible deniability, documented in `leabharlann/gemini_deep_research/law/legal_defense_against_false_accusations.pdf`). Consider a generalized hypothetical case in **Northern Ireland**:
1. Rumours reach **`"Subject A"`** (an innocent citizen) that their name has been posted on a local **Facebook vigilante "child predator hunter" page/group** in Northern Ireland.
2. Assuming a case of mistaken identity, `"Subject A"` messages the group politely asking for basic factual particulars: *what date, what location, or any detail of what they have allegedly done*.
3. Instead of answering or correcting the error, the group admins **immediately block `"Subject A"`** and leave the accusation circulating—creating **Blocked-Victim Evidentiary Blindness** (`"Subject A"` can no longer load the group, view comments, copy post permalinks, or see whether physical threats are escalating, while thousands of local users still see the defamatory thread).
4. `"Subject A"` reports the group to Facebook/Meta, encountering standard **reporting dark patterns** (in-app menus hiding blocked pages or routing reports into generic *"Other"* queues auto-closed without human review, as documented in `uk_ireland_social_media_regulation_child_safety.pdf`).

#### How the Paid Researcher / Legal-Tech Analyst Uses the Open Repository Backend
Running `analyze_vigilante_false_accusation_block_case()` together with DuckDB queries against `platform_disclosure_matrix` and `platform_policy_documents` reveals five concrete findings across the 7 platforms:

1. **Solving Blocked-Victim Evidentiary Blindness**:
   - When Meta/Instagram blocks `"Subject A"` from resolving a profile or group URL while logged in, in-app `"Report Profile"` flows often fail to surface the offending thread. Independent third-party witness capture of the **canonical numeric `FBID` / post permalink**, full-page HTML/screenshot timestamping, and **SHA-256 chain-of-custody hashing** (Stage-0 citizen evidence intake) preserves the exact Graph identifiers needed for platform legal notices and court orders.
2. **Bypassing In-App "Other" Dark Patterns via Statutory Notice Channels**:
   - Generic Community Standards clicks routinely hit automated *"does not violate"* loops because bots miss context. By contrast, **Meta's unauthenticated Defamation / Unlawful Content & EU DSA Art. 16 / UK Legal Removal web portals** route structured legal notices (identifying the exact numeric post URL, falsity statement, and jurisdiction) to legal-operations queues at `Meta Platforms Ireland Ltd.` / `Meta Platforms, Inc.`.
3. **The 90-Day Preservation Race When Vigilante Admins Delete Posts**:
   - Vigilante groups frequently delete a post days later once confronted, claiming it never existed. Under Meta, Discord, WhatsApp, and Instagram Law Enforcement Guidelines, deleted server records and admin-role audit logs can purge permanently unless a formal **90-day statutory preservation request** is lodged promptly by police (`PSNI` / `An Garda Síochána`) upon receiving a harassment/stalking/threats crime reference.
4. **Cross-Platform Spillover Comparison (Meta vs WhatsApp vs Telegram vs Signal)**:
   - Queries against `platform_disclosure_matrix` show why spillover matters: if a Facebook vigilante post is screenshotted and forwarded through local **WhatsApp** groups (`WhatsApp Ireland Limited` retains group-membership graphs; recipients can forward the last 5 decrypted messages via Report), **Telegram** channels (cloud-hosted + IP/phone producible under valid judicial order), or **Signal** (zero server metadata beyond creation/last-seen timestamps, requiring recipient-device evidence).
5. **Northern Ireland Legal & Statutory Remedies Matrix**:
   - **Criminal / Policing (`PSNI`)**: *Protection from Stalking Act (Northern Ireland) 2022* s.1 (course of conduct including `online_publication` & proxy incitement causing fear of violence or serious alarm/distress; ss.6–16 Stalking Protection Orders), *Malicious Communications (Northern Ireland) Order 1988*, *Communications Act 2003* s.127 / *Online Safety Act 2023* (false communications offence sending known false message intending non-trivial psychological or physical harm), and NPCC / PSNI policy discouraging vigilante "paedophile hunter" activity due to mistaken-identity violence and ECHR Art. 8 / Art. 6 violations (*Sutherland v UK*).
   - **Civil & Data-Protection Remedies**: *Defamation Act (Northern Ireland) 2022* (false imputation of a serious criminal offence against children carries grave serious-harm presumption), *Norwich Pharmacal* High Court disclosure orders compelling platform identification of anonymous page administrators, and UK GDPR / *Data Protection Act 2018* Art. 17 right-to-erasure notices.

---

## 4. Example DuckDB SQL Queries Anyone Can Run Over `platform_official_policies`

```sql
-- 1. Compare E2EE wire protection vs cloud-backup key exceptions across all 7 platforms
SELECT
    platform_id,
    display_name,
    eu_controller,
    wire_e2ee_default,
    cloud_backup_exception,
    notifies_user_by_default_absent_ndo,
    preservation_days
FROM platform_official_policies.platform_disclosure_matrix
ORDER BY platform_id;

-- 2. Find every official policy document addressing blocked-victim reporting, DSA/OSA, or NDO gag orders
SELECT
    platform_id,
    policy_category,
    title,
    url
FROM platform_official_policies.platform_policy_documents
WHERE content_text ILIKE '%non-disclosure%'
   OR content_text ILIKE '%blocked%'
   OR content_text ILIKE '%Digital Services Act%'
ORDER BY platform_id, policy_category;
```
