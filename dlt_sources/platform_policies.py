"""dlt_sources.platform_policies — Open 7-Platform Official Policy & Disclosure DLT Source.

Ingests publicly available official Terms of Service, Community Standards/Guidelines,
Privacy Policies, End-to-End Encryption (E2EE) & Cloud-Backup Security Whitepapers,
EU DSA / UK OSA Reporting Guides, and Law-Enforcement Operational Guidelines across:
  1. Discord (`discord`)
  2. Meta / Facebook (`meta_facebook`)
  3. Instagram (`instagram`)
  4. Telegram (`telegram`)
  5. Signal (`signal`)
  6. WhatsApp (`whatsapp`)
  7. Apple iMessage (`apple_imessage`)

Follows Cianfhoghlaim data-platform conventions:
  - Located in the open root `dlt_sources/` package so anyone cloning the repository
    can query, join, embed, and extend it without restriction.
  - Honours `USE_LOCAL_SCRAPES=true` (offline-first default): yields deterministic
    structured policy documents and the 7-platform disclosure matrix from
    `stedding/ingest_queue/platform_policies/` + the in-tree canonical handbook
    (`docs/PLATFORM-POLICIES-AND-RADICALISATION-CASE-STUDIES.md`) with zero external
    network calls unless `USE_LOCAL_SCRAPES=false`.
  - Uses idempotent `write_disposition="merge"` with explicit `primary_key` columns.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE_DIR = REPO_ROOT / "stedding" / "ingest_queue" / "platform_policies"
IN_TREE_POLICY_HANDBOOK = REPO_ROOT / "docs" / "PLATFORM-POLICIES-AND-RADICALISATION-CASE-STUDIES.md"


@dataclass(frozen=True)
class PlatformPolicyEndpoint:
    """One official public policy, security, or law-enforcement guideline document."""

    doc_id: str
    platform_id: str
    policy_category: str  # "terms" | "community_rules" | "privacy" | "law_enforcement" | "security_e2ee" | "reporting_dsa_osa"
    title: str
    url: str
    eu_controller: str
    us_or_global_controller: str
    cache_filename: str
    baseline_summary: str


OFFICIAL_PLATFORM_POLICY_ENDPOINTS: tuple[PlatformPolicyEndpoint, ...] = (
    # --- 1. Discord ---
    PlatformPolicyEndpoint(
        doc_id="discord_terms_of_service",
        platform_id="discord",
        policy_category="terms",
        title="Discord Terms of Service",
        url="https://discord.com/terms",
        eu_controller="Discord Netherlands BV (Amsterdam, NL)",
        us_or_global_controller="Discord Inc. (San Francisco, CA, US)",
        cache_filename="discord_terms.txt",
        baseline_summary=(
            "Governs Discord account creation, minimum digital age of consent by jurisdiction, "
            "server ownership responsibilities, API/bot automation limits, and prohibition on unlawful fraud."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="discord_community_guidelines",
        platform_id="discord",
        policy_category="community_rules",
        title="Discord Community Guidelines (Harassment, Extremism & Financial Fraud)",
        url="https://discord.com/guidelines",
        eu_controller="Discord Netherlands BV (Amsterdam, NL)",
        us_or_global_controller="Discord Inc. (San Francisco, CA, US)",
        cache_filename="discord_guidelines.txt",
        baseline_summary=(
            "Prohibits targeted harassment, doxxing, violent extremism and hate organizations "
            "(including coded/sanitized white-supremacist promotion), non-consensual content, "
            "and coordinated financial scams including cryptocurrency pump-and-dump servers."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="discord_privacy_policy",
        platform_id="discord",
        policy_category="privacy",
        title="Discord Privacy Policy (Retention & EEA Controller Discord Netherlands BV)",
        url="https://discord.com/privacy",
        eu_controller="Discord Netherlands BV (Amsterdam, NL)",
        us_or_global_controller="Discord Inc. (San Francisco, CA, US)",
        cache_filename="discord_privacy.txt",
        baseline_summary=(
            "Documents persistent server-side storage of text-channel messages, attachments, "
            "guild role hierarchies, and IP session telemetry, contrasted with ephemeral real-time "
            "voice/video media streams (DAVE protocol) that are not recorded by Discord."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="discord_law_enforcement_guidelines",
        platform_id="discord",
        policy_category="law_enforcement",
        title="Discord Law Enforcement Guidelines (Snowflake UIDs, Preservation & NDOs)",
        url="https://discord.com/safety/law-enforcement-guidelines",
        eu_controller="Discord Netherlands BV (Amsterdam, NL)",
        us_or_global_controller="Discord Inc. (San Francisco, CA, US)",
        cache_filename="discord_law_enforcement.txt",
        baseline_summary=(
            "Requires immutable 17-19 digit Snowflake user/guild/channel/message IDs, honors 90-day "
            "statutory preservation requests, supports emergency life-safety disclosures, and notifies "
            "users of legal process by default unless prohibited by a binding Non-Disclosure Order (NDO)."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="discord_transparency_reports",
        platform_id="discord",
        policy_category="reporting_dsa_osa",
        title="Discord Safety & Legal Transparency Reports",
        url="https://discord.com/safety-transparency-reports",
        eu_controller="Discord Netherlands BV (Amsterdam, NL)",
        us_or_global_controller="Discord Inc. (San Francisco, CA, US)",
        cache_filename="discord_transparency.txt",
        baseline_summary=(
            "Publishes quarterly enforcement data across violent extremism, financial fraud/scams, "
            "child safety, harassment, EU Digital Services Act notices, and government legal requests."
        ),
    ),
    # --- 2. Meta / Facebook ---
    PlatformPolicyEndpoint(
        doc_id="meta_community_standards",
        platform_id="meta_facebook",
        policy_category="community_rules",
        title="Meta Community Standards (Bullying, Harassment, Coordinating Harm & Exploitation)",
        url="https://transparency.meta.com/policies/community-standards/",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="meta_community_standards.txt",
        baseline_summary=(
            "Covers Bullying and Harassment, Coordinating Harm and Promoting Crime (including outing, "
            "doxxing, and vigilante incitement), Hate Speech, Human Exploitation, Fraud/Deception, "
            "and restrictions on conversion-therapy promotion."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="meta_privacy_policy",
        platform_id="meta_facebook",
        policy_category="privacy",
        title="Meta Privacy Policy (Facebook Groups/Pages vs Messenger E2EE)",
        url="https://www.facebook.com/privacy/policy/",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="meta_privacy_policy.txt",
        baseline_summary=(
            "Details Meta Platforms Ireland Ltd. EEA controller obligations, server-stored Facebook "
            "Groups, Pages, admin rosters, comments, and IP/device logs, contrasted with default "
            "Labyrinth-protocol E2EE on personal 1:1 Messenger threads."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="meta_law_enforcement_guidelines",
        platform_id="meta_facebook",
        policy_category="law_enforcement",
        title="Meta Safety — Operational Guidelines for Law Enforcement Authorities",
        url="https://www.facebook.com/safety/groups/law/guidelines/",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="meta_law_enforcement.txt",
        baseline_summary=(
            "Specifies Law Enforcement Online Request System (LEORS) requirements, immutable numeric "
            "FBID/vanity URL resolution, 90-day account preservation holds before deleted Page/Group "
            "logs purge, EU e-Evidence / UK COPO service rules, and user-notice rules absent a judicial NDO."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="meta_dsa_and_defamation_notices",
        platform_id="meta_facebook",
        policy_category="reporting_dsa_osa",
        title="Meta EU Digital Services Act (DSA) & Unlawful Content / Defamation Notice Hub",
        url="https://transparency.meta.com/regulations/digital-services-act/",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="meta_dsa_transparency.txt",
        baseline_summary=(
            "Documents EU DSA Article 16 Notice-and-Action and legal defamation/harassment web forms "
            "that accept canonical numeric post/group permalinks even when an offending Page or Group "
            "admin has blocked the victim from in-app viewing."
        ),
    ),
    # --- 3. Instagram ---
    PlatformPolicyEndpoint(
        doc_id="instagram_community_guidelines",
        platform_id="instagram",
        policy_category="community_rules",
        title="Instagram Community Guidelines & Teen Account Safety Protections",
        url="https://help.instagram.com/477434105621119",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="instagram_guidelines.txt",
        baseline_summary=(
            "Defines rules on targeted harassment, blackmail, hate speech, financial/crypto affiliate "
            "fraud, and Teen Account default messaging/contact restrictions."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="instagram_law_enforcement_guidelines",
        platform_id="instagram",
        policy_category="law_enforcement",
        title="Instagram Information for Law Enforcement",
        url="https://help.instagram.com/494561080557017",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="instagram_law_enforcement.txt",
        baseline_summary=(
            "Explains immutable numeric Instagram User ID resolution (because @handles are mutable), "
            "90-day preservation via Meta LEORS, standard DM/Story/Broadcast server retention, and NDO policy."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="instagram_harassment_and_blocked_reporting",
        platform_id="instagram",
        policy_category="reporting_dsa_osa",
        title="Instagram Harassment, Impersonation & Defamation Web Reporting",
        url="https://help.instagram.com/2922067214679225",
        eu_controller="Meta Platforms Ireland Ltd. (Dublin, IE)",
        us_or_global_controller="Meta Platforms, Inc. (Menlo Park, CA, US)",
        cache_filename="instagram_blocked_reporting.txt",
        baseline_summary=(
            "Provides unauthenticated Help Center legal/harassment reporting channels for targets "
            "who lack an Instagram account or have been blocked by the offending account."
        ),
    ),
    # --- 4. Telegram ---
    PlatformPolicyEndpoint(
        doc_id="telegram_terms_of_service",
        platform_id="telegram",
        policy_category="terms",
        title="Telegram Terms of Service",
        url="https://telegram.org/tos",
        eu_controller="EDSR — European Digital Services Representative (Brussels, BE)",
        us_or_global_controller="Telegram FZ-LLC (Dubai, UAE) / Telegram Messenger Inc. (BVI)",
        cache_filename="telegram_tos.txt",
        baseline_summary=(
            "Prohibits scam/fraud schemes, violence incitement, and illegal content across public "
            "Telegram channels, 200,000-member supergroups, bots, and sticker packs."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="telegram_privacy_policy_and_le",
        platform_id="telegram",
        policy_category="law_enforcement",
        title="Telegram Privacy Policy (§8.3 Law Enforcement Disclosure & EU DSA EDSR)",
        url="https://telegram.org/privacy",
        eu_controller="EDSR — European Digital Services Representative (Brussels, BE)",
        us_or_global_controller="Telegram FZ-LLC (Dubai, UAE) / Telegram Messenger Inc. (BVI)",
        cache_filename="telegram_privacy.txt",
        baseline_summary=(
            "Distinguishes server-stored MTProto Cloud Chats/Channels/Supergroups from device-only "
            "E2EE Secret Chats; Section 8.3 states IP addresses and phone numbers may be disclosed "
            "to judicial authorities upon valid court order; designates EDSR (Brussels) for EU DSA/e-Evidence."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="telegram_faq_e2ee_vs_cloud",
        platform_id="telegram",
        policy_category="security_e2ee",
        title="Telegram FAQ — Cloud Chats, Supergroups, Broadcast Channels vs Secret Chats",
        url="https://telegram.org/faq",
        eu_controller="EDSR — European Digital Services Representative (Brussels, BE)",
        us_or_global_controller="Telegram FZ-LLC (Dubai, UAE) / Telegram Messenger Inc. (BVI)",
        cache_filename="telegram_faq.txt",
        baseline_summary=(
            "Clarifies that Telegram groups, supergroups, and broadcast channels are Cloud Chats "
            "(not end-to-end encrypted), whereas only 1:1 Secret Chats use client-to-client E2EE "
            "with optional self-destruct timers and zero cloud backup."
        ),
    ),
    # --- 5. Signal ---
    PlatformPolicyEndpoint(
        doc_id="signal_terms_and_privacy",
        platform_id="signal",
        policy_category="security_e2ee",
        title="Signal Terms of Service & Zero-Knowledge Privacy Policy",
        url="https://signal.org/legal/",
        eu_controller="None (Signal Technology Foundation / Signal Messenger, LLC — US non-profit)",
        us_or_global_controller="Signal Messenger, LLC / Signal Technology Foundation (Mountain View, CA, US)",
        cache_filename="signal_legal.txt",
        baseline_summary=(
            "All 1:1 messages, group chats, calls, profiles, and contacts use end-to-end Signal Protocol "
            "(PQXDH + Double Ratchet), Sealed Sender metadata minimization, and zero-knowledge private "
            "group state so Signal servers hold neither message content nor group membership lists."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="signal_government_requests_bigbrother",
        platform_id="signal",
        policy_category="law_enforcement",
        title="Signal Government Requests & Grand Jury Subpoena Transparency Archive",
        url="https://signal.org/bigbrother/",
        eu_controller="None (Signal Technology Foundation / Signal Messenger, LLC — US non-profit)",
        us_or_global_controller="Signal Messenger, LLC / Signal Technology Foundation (Mountain View, CA, US)",
        cache_filename="signal_bigbrother.txt",
        baseline_summary=(
            "Publishes verbatim subpoena and court-order responses demonstrating Signal can only produce "
            "two server fields for a target phone number: (1) Unix timestamp of account creation and "
            "(2) date of last connection to Signal servers."
        ),
    ),
    # --- 6. WhatsApp ---
    PlatformPolicyEndpoint(
        doc_id="whatsapp_terms_of_service",
        platform_id="whatsapp",
        policy_category="terms",
        title="WhatsApp Terms of Service",
        url="https://www.whatsapp.com/legal/terms-of-service",
        eu_controller="WhatsApp Ireland Limited (Dublin, IE)",
        us_or_global_controller="WhatsApp LLC (Menlo Park, CA, US)",
        cache_filename="whatsapp_terms.txt",
        baseline_summary=(
            "Prohibits automated bulk messaging, fraudulent investment clubs, impersonation, "
            "harassment, and unlawful content distribution."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="whatsapp_privacy_policy_eea",
        platform_id="whatsapp",
        policy_category="privacy",
        title="WhatsApp EEA / Ireland Privacy Policy (WhatsApp Ireland Limited)",
        url="https://www.whatsapp.com/legal/privacy-policy-eea",
        eu_controller="WhatsApp Ireland Limited (Dublin, IE)",
        us_or_global_controller="WhatsApp LLC (Menlo Park, CA, US)",
        cache_filename="whatsapp_privacy_eea.txt",
        baseline_summary=(
            "Contrasts Signal-protocol E2EE message bodies (deleted from servers upon delivery) "
            "against server-retained E.164 account info, IP connection logs, unencrypted group-membership "
            "lists, user-triggered 5-message abuse reports, and standard vs E2EE cloud backups."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="whatsapp_law_enforcement_guidelines",
        platform_id="whatsapp",
        policy_category="law_enforcement",
        title="WhatsApp Information for Law Enforcement Authorities",
        url="https://faq.whatsapp.com/808280033839222",
        eu_controller="WhatsApp Ireland Limited (Dublin, IE)",
        us_or_global_controller="WhatsApp LLC (Menlo Park, CA, US)",
        cache_filename="whatsapp_law_enforcement.txt",
        baseline_summary=(
            "Explains why WhatsApp cannot produce delivered message content due to E2EE, specifies "
            "producible subscriber, IP, and group-participant records under valid judicial orders, "
            "90-day preservation holds, and user-notice defaults absent a binding NDO."
        ),
    ),
    # --- 7. Apple iMessage ---
    PlatformPolicyEndpoint(
        doc_id="apple_law_enforcement_guidelines_outside_us",
        platform_id="apple_imessage",
        policy_category="law_enforcement",
        title="Apple Legal Process Guidelines — Government & Law Enforcement Outside the US",
        url="https://www.apple.com/legal/privacy/law-enforcement-guidelines-outside-us.pdf",
        eu_controller="Apple Distribution International Ltd. (Cork, IE)",
        us_or_global_controller="Apple Inc. (Cupertino, CA, US)",
        cache_filename="apple_le_outside_us.txt",
        baseline_summary=(
            "Defines service procedures on Apple Distribution International Ltd. (Cork, Ireland), "
            "25-30 day iMessage capability/APNs log retention prior to preservation, customer notice "
            "policy absent valid NDO, and iCloud Backup content production rules."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="apple_imessage_pq3_security_overview",
        platform_id="apple_imessage",
        policy_category="security_e2ee",
        title="Apple Platform Security — iMessage Security & PQ3 Post-Quantum Protocol",
        url="https://support.apple.com/guide/security/imessage-security-overview-sec70e68c949/web",
        eu_controller="Apple Distribution International Ltd. (Cork, IE)",
        us_or_global_controller="Apple Inc. (Cupertino, CA, US)",
        cache_filename="apple_imessage_pq3.txt",
        baseline_summary=(
            "Documents device-to-device PQ3 post-quantum end-to-end encryption with ongoing rekeying "
            "and Contact Key Verification so Apple cannot decrypt iMessage wire traffic in transit."
        ),
    ),
    PlatformPolicyEndpoint(
        doc_id="apple_icloud_adp_boundary",
        platform_id="apple_imessage",
        policy_category="privacy",
        title="Apple iCloud Data Security Overview (Standard vs Advanced Data Protection E2EE)",
        url="https://support.apple.com/en-gb/102651",
        eu_controller="Apple Distribution International Ltd. (Cork, IE)",
        us_or_global_controller="Apple Inc. (Cupertino, CA, US)",
        cache_filename="apple_icloud_adp.txt",
        baseline_summary=(
            "Establishes the decisive forensic boundary: under Standard iCloud protection, iCloud Backups "
            "(which can include Messages backup keys) are decryptable by Apple under valid warrant; when "
            "Advanced Data Protection (ADP) is enabled, Apple holds zero keys, and transparent Family Sharing "
            "/ Screen Time parental controls remain strictly OS-disclosed."
        ),
    ),
)


SEVEN_PLATFORM_DISCLOSURE_MATRIX: tuple[dict[str, Any], ...] = (
    {
        "platform_id": "discord",
        "display_name": "Discord",
        "eu_controller": "Discord Netherlands BV (Amsterdam, NL)",
        "us_or_global_controller": "Discord Inc. (San Francisco, CA, US)",
        "immutable_uid_format": "17-19 digit numeric Snowflake ID",
        "wire_e2ee_default": False,
        "wire_encryption_model": "TLS in transit + server-stored persistent text logs; DAVE E2EE for live A/V streams only",
        "server_can_produce_message_content": True,
        "cloud_backup_exception": "Text messages, attachments, and role audit logs persist on Discord servers until deleted or purged.",
        "retained_server_metadata": "Snowflake UID, email, verified phone, IP login logs, guild/channel memberships, tiered roles, invite creator IDs, billing metadata",
        "group_graph_visible_to_server": True,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "Public Discord Trust & Safety / EU DSA web form accepts Snowflake guild/channel/message URLs without active server membership.",
        "dsa_osa_applicable": True,
    },
    {
        "platform_id": "meta_facebook",
        "display_name": "Meta (Facebook & Messenger)",
        "eu_controller": "Meta Platforms Ireland Ltd. (Dublin, IE)",
        "us_or_global_controller": "Meta Platforms, Inc. (Menlo Park, CA, US)",
        "immutable_uid_format": "8-20 digit numeric FBID / Group ID / Page ID",
        "wire_e2ee_default": False,
        "wire_encryption_model": "Facebook Groups, Pages, Feeds & Comments are server-stored cleartext; 1:1 personal Messenger defaults to Labyrinth E2EE",
        "server_can_produce_message_content": True,
        "cloud_backup_exception": "Facebook Groups/Pages/Posts are fully server-accessible; Messenger E2EE backups use user PIN/passkey HSM.",
        "retained_server_metadata": "Numeric FBID, email/phone, IP & device logs, Group admin/moderator audit logs, Page role history, block edges, ad billing",
        "group_graph_visible_to_server": True,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "Use unauthenticated Meta Defamation / EU DSA Art. 16 Notice-and-Action web portal with third-party numeric post/group permalink (bypasses in-app block blindness & 'Other' auto-close queues).",
        "dsa_osa_applicable": True,
    },
    {
        "platform_id": "instagram",
        "display_name": "Instagram",
        "eu_controller": "Meta Platforms Ireland Ltd. (Dublin, IE)",
        "us_or_global_controller": "Meta Platforms, Inc. (Menlo Park, CA, US)",
        "immutable_uid_format": "8-20 digit numeric Instagram User ID",
        "wire_e2ee_default": False,
        "wire_encryption_model": "Posts, Stories, Reels, Broadcast Channels, and default DMs are server-stored (E2EE DMs remain opt-in)",
        "server_can_produce_message_content": True,
        "cloud_backup_exception": "Standard DMs, Story archives, and Accounts Center linkage reside on Meta servers.",
        "retained_server_metadata": "Numeric IG UID, linked FBID, email/phone, IP/session history, follower/block timestamps, Broadcast Channel rosters",
        "group_graph_visible_to_server": True,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "Unauthenticated Instagram Help Center Defamation, Harassment & Impersonation web forms accept URLs even when target @handle is blocked.",
        "dsa_osa_applicable": True,
    },
    {
        "platform_id": "telegram",
        "display_name": "Telegram",
        "eu_controller": "EDSR — European Digital Services Representative (Brussels, BE)",
        "us_or_global_controller": "Telegram FZ-LLC (Dubai, UAE) / Telegram Messenger Inc. (BVI — no UK-US COPO route)",
        "immutable_uid_format": "6-16 digit numeric Telegram User / Channel ID",
        "wire_e2ee_default": False,
        "wire_encryption_model": "Public Channels, 200k Supergroups & default Cloud Chats use MTProto server-client encryption; only 1:1 Secret Chats are E2EE",
        "server_can_produce_message_content": True,
        "cloud_backup_exception": "Cloud Chats, Supergroups, and Channels are stored on Telegram cloud servers; 1:1 Secret Chats are device-bound with zero cloud copy.",
        "retained_server_metadata": "Numeric Telegram ID, registered phone number, IP address logs (§8.3 Privacy Policy), public @username & public channel admin bindings",
        "group_graph_visible_to_server": True,
        "notifies_user_by_default_absent_ndo": False,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "EU DSA portal via EDSR (Brussels), abuse@telegram.org, and @notoscam; track numeric channel IDs across mirror-channel migrations.",
        "dsa_osa_applicable": True,
    },
    {
        "platform_id": "signal",
        "display_name": "Signal",
        "eu_controller": "None (no EU establishment)",
        "us_or_global_controller": "Signal Messenger, LLC / Signal Technology Foundation (Mountain View, CA, US)",
        "immutable_uid_format": "E.164 phone number / Signal ACI UUID",
        "wire_e2ee_default": True,
        "wire_encryption_model": "100% E2EE across all 1:1, group, and voice/video traffic (Signal Protocol PQXDH + Sealed Sender + private group system)",
        "server_can_produce_message_content": False,
        "cloud_backup_exception": "Zero provider-decryptable cloud backup; local backups require user-held 30-digit passphrase.",
        "retained_server_metadata": "Unix timestamp of account creation and date of last connection to Signal servers ONLY",
        "group_graph_visible_to_server": False,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 0,
        "blocked_victim_reporting_path": "Recipient client-side spam/abuse report; content recovery in criminal inquiries relies on lawful physical device examination.",
        "dsa_osa_applicable": False,
    },
    {
        "platform_id": "whatsapp",
        "display_name": "WhatsApp",
        "eu_controller": "WhatsApp Ireland Limited (Dublin, IE)",
        "us_or_global_controller": "WhatsApp LLC (Menlo Park, CA, US)",
        "immutable_uid_format": "E.164 phone number (e.g. +353... / +44...)",
        "wire_e2ee_default": True,
        "wire_encryption_model": "100% Signal-Protocol E2EE for message bodies, calls, and media in transit (purged from WhatsApp servers on delivery)",
        "server_can_produce_message_content": False,
        "cloud_backup_exception": "If target backs up to Google Drive / iCloud WITHOUT WhatsApp E2EE Backup enabled, cloud host may hold producible backup; if E2EE Backup (64-digit key/passkey) is on, zero provider decryption.",
        "retained_server_metadata": "E.164 phone number, IP connection logs, device info, UNENCRYPTED group-membership & admin lists, profile/about metadata",
        "group_graph_visible_to_server": True,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "In-app Report forwards the last 5 decrypted messages from the reporter's client to WhatsApp Trust & Safety; EU DSA notices route to WhatsApp Ireland Limited.",
        "dsa_osa_applicable": True,
    },
    {
        "platform_id": "apple_imessage",
        "display_name": "Apple iMessage",
        "eu_controller": "Apple Distribution International Ltd. (Cork, IE)",
        "us_or_global_controller": "Apple Inc. (Cupertino, CA, US)",
        "immutable_uid_format": "Apple Account email / E.164 phone / DSID",
        "wire_e2ee_default": True,
        "wire_encryption_model": "100% PQ3 post-quantum device-to-device E2EE in wire transit + optional Contact Key Verification",
        "server_can_produce_message_content": False,
        "cloud_backup_exception": "CRITICAL SPLIT: If iCloud Backup / Messages in iCloud is enabled WITHOUT Advanced Data Protection (ADP), Apple holds backup keys and CAN produce message backups under valid judicial warrant; if ADP is enabled, Apple holds ZERO keys.",
        "retained_server_metadata": "Apple Account subscriber info, APNs push-session IP logs (~25-30 day rolling window unless preserved), iMessage capability lookup timestamps (zero message content)",
        "group_graph_visible_to_server": False,
        "notifies_user_by_default_absent_ndo": True,
        "preservation_days": 90,
        "blocked_victim_reporting_path": "Client-side Report Junk on unsolicited messages; lawful family supervision uses transparent OS Family Sharing / Screen Time.",
        "dsa_osa_applicable": False,
    },
)


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "true").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _fetch_policy_text(
    endpoint: PlatformPolicyEndpoint,
    *,
    cache_dir: Path,
    use_local_scrapes: bool,
    timeout_seconds: float = 15.0,
) -> tuple[str, str]:
    """Return ``(content_text, fetch_source)`` honouring offline-first cache policy."""
    cached = cache_dir / endpoint.cache_filename
    if use_local_scrapes and cached.exists():
        return cached.read_text(encoding="utf-8", errors="replace"), "local_cache"

    if use_local_scrapes:
        # Deterministic offline baseline synthesized from the verified endpoint summary
        synthesized = (
            f"# {endpoint.title}\n\n"
            f"- **Platform**: `{endpoint.platform_id}`\n"
            f"- **Category**: `{endpoint.policy_category}`\n"
            f"- **Canonical URL**: {endpoint.url}\n"
            f"- **EU / EEA Controller**: {endpoint.eu_controller}\n"
            f"- **US / Global Controller**: {endpoint.us_or_global_controller}\n\n"
            f"## Verified Public Policy Summary\n\n{endpoint.baseline_summary}\n"
        )
        return synthesized, "in_tree_verified_baseline"

    try:
        import httpx

        resp = httpx.get(
            endpoint.url,
            timeout=timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "cianfhoghlaim-codeolas/1.0"},
        )
        resp.raise_for_status()
        text = resp.text
        cache_dir.mkdir(parents=True, exist_ok=True)
        cached.write_text(text, encoding="utf-8")
        return text, "live_http"
    except Exception as exc:
        logger.warning(
            "platform_policy_fetch_failed",
            doc_id=endpoint.doc_id,
            url=endpoint.url,
            error=str(exc),
        )
        if cached.exists():
            return cached.read_text(encoding="utf-8", errors="replace"), "stale_cache"
        return endpoint.baseline_summary, f"fallback_baseline:{type(exc).__name__}"


@dlt.source(name="platform_official_policies")
def platform_official_policies_source(
    *,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    use_local_scrapes: bool | None = None,
):
    """DLT source for official policy docs & disclosure matrices across all 7 messaging/social platforms."""
    resolved_cache = Path(cache_dir)
    offline = _use_local_scrapes() if use_local_scrapes is None else use_local_scrapes

    @dlt.resource(
        name="platform_policy_documents",
        write_disposition="merge",
        primary_key=["doc_id"],
    )
    def platform_policy_documents() -> Iterator[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()

        # 1. Yield the in-tree canonical handbook first (always present offline).
        if IN_TREE_POLICY_HANDBOOK.is_file():
            text = IN_TREE_POLICY_HANDBOOK.read_text(encoding="utf-8", errors="replace")
            yield {
                "doc_id": "in_tree_platform_policies_and_radicalisation_handbook",
                "platform_id": "cross_platform_7",
                "policy_category": "canonical_handbook",
                "title": "7-Platform Official Policy Pipeline & Deep-Research Radicalisation Case-Study Tangents",
                "url": f"file://{IN_TREE_POLICY_HANDBOOK}",
                "eu_controller": "Multi-controller (IE / NL / BE / US)",
                "us_or_global_controller": "Multi-controller (US / UAE / BVI)",
                "fetch_source": "in_tree_repo",
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "char_count": len(text),
                "content_text": text,
                "fetched_at": now,
            }

        # 2. Yield each of the 23 official platform policy endpoints across the 7 platforms.
        for ep in OFFICIAL_PLATFORM_POLICY_ENDPOINTS:
            text, fetch_source = _fetch_policy_text(
                ep,
                cache_dir=resolved_cache,
                use_local_scrapes=offline,
            )
            yield {
                "doc_id": ep.doc_id,
                "platform_id": ep.platform_id,
                "policy_category": ep.policy_category,
                "title": ep.title,
                "url": ep.url,
                "eu_controller": ep.eu_controller,
                "us_or_global_controller": ep.us_or_global_controller,
                "fetch_source": fetch_source,
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "char_count": len(text),
                "content_text": text,
                "fetched_at": now,
            }

    @dlt.resource(
        name="platform_disclosure_matrix",
        write_disposition="merge",
        primary_key=["platform_id"],
    )
    def platform_disclosure_matrix() -> Iterator[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()
        for row in SEVEN_PLATFORM_DISCLOSURE_MATRIX:
            yield {
                **row,
                "updated_at": now,
            }

    return platform_policy_documents, platform_disclosure_matrix


__all__ = [
    "DEFAULT_CACHE_DIR",
    "IN_TREE_POLICY_HANDBOOK",
    "OFFICIAL_PLATFORM_POLICY_ENDPOINTS",
    "SEVEN_PLATFORM_DISCLOSURE_MATRIX",
    "PlatformPolicyEndpoint",
    "platform_official_policies_source",
]
