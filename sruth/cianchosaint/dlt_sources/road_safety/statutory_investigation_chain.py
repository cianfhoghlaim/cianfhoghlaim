"""7-Stage Statutory Investigation Chain Engine: License Plate -> Registered Keeper -> Driver -> Social Media Group Access.

Models the lawful, behind-the-scenes statutory powers, judicial/rank authorisations, and
oversight bodies across:
- England & Wales (`UK-ENG` / `UK-ENG-LON` — Metropolitan Police & 43 territorial forces)
- Northern Ireland (`UK-NIR` — Police Service of Northern Ireland / PSNI)
- Republic of Ireland (`IE` — An Garda Síochána)

Hard Legal Boundary (`osint_ceiling_enforced = True`):
- Members of the public have ZERO lawful access to registered-keeper identities or private
  social media groups. Citizen workflows in CIANCHOSAINT terminate at Stage 0 (evidential
  photography + SHA-256 chain of custody + human-reviewed official portal submission).
- Stages 1-7 document the statutory powers available strictly to sworn police authorities
  and independent judicial / IPCO / NIPB oversight bodies.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

# Canonical offence codes that trigger serious-offence digital/warrant escalation
SERIOUS_ESCALATION_OFFENCES: frozenset[str] = frozenset(
    {
        "LASER_POINTER_FROM_VEHICLE",
        "COORDINATED_STREET_RACING_OR_CONVOY",
        "DANGEROUS_DRIVING_OR_HARASSMENT",
        "SCHOOL_ZONE_SPEEDING",
    }
)


@dataclass(frozen=True)
class StatutoryStage:
    """One lawful procedural stage in the Plate -> Social Media Group investigation chain."""

    stage_number: int
    stage_name: str
    actor: str  # "CITIZEN_PUBLIC" | "SWORN_POLICE_OFFICER" | "SPECIALIST_DIGITAL_UNIT" | "JUDICIAL_AUTHORITY"
    lawful_for_public: bool
    statutory_authority: str
    authorising_level: str
    oversight_body: str
    operational_mechanism: str
    key_threshold_or_safeguard: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_jurisdiction(jurisdiction_code: str) -> str:
    code = (jurisdiction_code or "").strip().upper()
    if code in {"UK-NIR", "NI", "PSNI", "NORTHERN_IRELAND"}:
        return "UK-NIR"
    if code in {"IE", "ROI", "GARDA", "AN_GARDA_SIOCHANA", "IRELAND"}:
        return "IE"
    return "UK-ENG"


def classify_witness_description_offences(description: str) -> list[str]:
    """Deterministically classify a brief witness description into canonical road-hazard offence codes."""
    text = (description or "").lower()
    offences: list[str] = []
    if any(k in text for k in ("laser", "green beam", "red beam", "pointer", "shone in eyes", "blinded")):
        offences.append("LASER_POINTER_FROM_VEHICLE")
    if any(k in text for k in ("fog light", "foglight", "fog lamp", "blaring", "dazzling", "high beam", "full beam", "light bar")):
        offences.append("ILLEGAL_DAYTIME_FOG_LIGHTS")
    if any(k in text for k in ("brake light", "brake pad", "riding brake", "brake check")):
        offences.append("CONSTANT_BRAKE_RIDING")
    if any(k in text for k in ("flash", "strobe", "flicker")):
        offences.append("FLASHING_OR_DAZZLING_LAMPS")
    if any(k in text for k in ("speed", "school", "shantalla", "st enda", "cooke", "hill", "racing", "raced")):
        offences.append("SCHOOL_ZONE_SPEEDING")
    if any(k in text for k in ("convoy", "group", "tiktok", "whatsapp", "snapchat", "instagram", "meet", "car meet")):
        offences.append("COORDINATED_STREET_RACING_OR_CONVOY")
    if any(k in text for k in ("obfuscat", "tinted plate", "mud", "tape", "missing plate", "illegal font", "spacing")):
        offences.append("OBFUSCATED_OR_MISSING_PLATE")
    if any(k in text for k in ("harass", "intimidat", "swerv", "tailgat", "dangerous", "reckless", "mount", "pavement")):
        offences.append("DANGEROUS_DRIVING_OR_HARASSMENT")
    return offences or ["DANGEROUS_DRIVING_OR_HARASSMENT"]


def _england_wales_stages(serious_offence: bool, has_laser: bool) -> list[StatutoryStage]:
    offence_statute = (
        "Laser Misuse (Vehicles) Act 2018 s.1 (shining/directing laser beam towards vehicle — "
        "indictable, up to 5 years imprisonment & unlimited fine); Road Traffic Act 1988 s.2 (Dangerous Driving)"
        if has_laser
        else "Road Traffic Act 1988 s.2/s.3 (Dangerous/Careless Driving); Road Vehicles Lighting Regulations 1989 Reg 25/27; VERA 1994"
    )
    return [
        StatutoryStage(
            stage_number=0,
            stage_name="Citizen Evidence Preservation & Portal Submission",
            actor="CITIZEN_PUBLIC",
            lawful_for_public=True,
            statutory_authority="Public right to photograph vehicles in public places; Met RoadSafe London / Operation Snap intake",
            authorising_level="Member of the public (manual review & submission; never auto-submitted)",
            oversight_body="UK GDPR / DPA 2018 (household/crime-reporting exemption when submitted directly to police)",
            operational_mechanism=(
                "Preserve original EXIF GPS/timestamps, SHA-256 hash, burst/Live Photo frames, and brief witness statement; "
                "submit via https://www.met.police.uk/ro/report/rti/rti-beta-2.1/report-a-road-traffic-incident/."
            ),
            key_threshold_or_safeguard="Citizens CANNOT look up registered keepers or private social media accounts.",
        ),
        StatutoryStage(
            stage_number=1,
            stage_name="License Plate (VRM) -> Registered Keeper Lookup",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="Police National Computer (PNC) / DVLA Swansea statutory policing gateway & ANPR National ANPR Service (NAS)",
            authorising_level="Authorised Police Officer / Traffic Process Unit (DPA 2018 Part 3)",
            oversight_body="ICO & Force Information Governance / Professional Standards",
            operational_mechanism="Query VRM on PNC/DVLA for Registered Keeper name, address, insurance (MID), MOT status, and ANPR movement history.",
            key_threshold_or_safeguard="Audited policing purpose required; unlawful PNC lookup is a criminal offence under s.170 DPA 2018.",
        ),
        StatutoryStage(
            stage_number=2,
            stage_name="Registered Keeper -> Named Driver Identification",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="Section 172, Road Traffic Act 1988 (Notice of Intended Prosecution & Driver Identification Requirement)",
            authorising_level="Chief Officer of Police / delegated Traffic Prosecution Unit",
            oversight_body="Magistrates' Court / Crown Prosecution Service (CPS)",
            operational_mechanism="Serve statutory s.172 notice compelling the registered keeper to identify who was driving at the exact date/time/location (28-day statutory deadline).",
            key_threshold_or_safeguard="Failure to identify the driver is a separate offence (6 penalty points + up to £1,000 fine).",
        ),
        StatutoryStage(
            stage_number=3,
            stage_name="Offence Escalation & Proportionality Gate",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority=offence_statute,
            authorising_level="Investigating Sergeant / Inspector (Roads Policing / CID)",
            oversight_body="CPS Charging Standards & College of Policing APP",
            operational_mechanism=(
                "Establish whether conduct crosses the serious-offence threshold (laser attack under Laser Misuse Act 2018, "
                "dangerous driving, repeat fatal-corridor reckless driving, or organised street-racing conspiracy) required for digital warrants."
                if serious_offence
                else "Minor lighting-only offences generally conclude via Fixed Penalty Notice / s.172 prosecution unless linked to repeat dangerous driving or conspiracy."
            ),
            key_threshold_or_safeguard="Article 8 ECHR necessity & proportionality test must be satisfied before seeking digital/comms powers.",
        ),
        StatutoryStage(
            stage_number=4,
            stage_name="Suspect Device Seizure & Forensic Group-Chat Extraction",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="PACE 1984 s.8 (Search Warrant), s.18/s.19/s.20 (Seizure of Electronic Devices) & RIPA 2000 s.49 (Encryption Disclosure Notice)",
            authorising_level="Magistrate / District Judge (warrant) & Inspector+ (PACE s.18); Digital Forensics Unit",
            oversight_body="Magistrates' / Crown Court & Forensic Science Regulator",
            operational_mechanism=(
                "Primary lawful route to read end-to-end encrypted WhatsApp, Snapchat, Signal, or Instagram group chats: "
                "lawfully seize suspect's mobile phone on arrest/warrant and extract group messages showing associates coordinating speeding or laser attacks."
            ),
            key_threshold_or_safeguard="Extraction must be strictly scoped to relevant timeframe/apps under Police, Crime, Sentencing and Courts Act 2022 digital-extraction rules.",
        ),
        StatutoryStage(
            stage_number=5,
            stage_name="Compelling Social Media Platforms & Communications Data",
            actor="SPECIALIST_DIGITAL_UNIT",
            lawful_for_public=False,
            statutory_authority=(
                "Investigatory Powers Act 2016 Part 3 (Communications Data via SPOC -> OCDA); "
                "PACE 1984 Schedule 1 (UK Production Order); Crime (Overseas Production Orders) Act 2019 (UK-US Data Access Agreement)"
            ),
            authorising_level="OCDA (IPA Part 3 metadata) / Crown Court Judge (PACE Sch. 1 & Overseas Production Order)",
            oversight_body="Investigatory Powers Commissioner's Office (IPCO) & Crown Court",
            operational_mechanism=(
                "Obtain subscriber/IP/account linkage metadata via IPA 2016 Part 3; apply to a Crown Court Judge for a UK-US "
                "Overseas Production Order compelling US-headquartered platforms (Meta, Google, Snap, X) to produce account/group records directly (bypassing slow MLAT)."
            ),
            key_threshold_or_safeguard="Serious crime threshold & independent judicial/OCDA authorisation mandatory; E2EE message content remains encrypted on-server.",
        ),
        StatutoryStage(
            stage_number=6,
            stage_name="Lawful Overt vs Covert Monitoring of Closed Social Media Groups",
            actor="SPECIALIST_DIGITAL_UNIT",
            lawful_for_public=False,
            statutory_authority="RIPA 2000 Part II (Directed Surveillance Authorisation & CHIS) + NPCC Open Source Investigation Guidance (Levels 1-5)",
            authorising_level="Superintendent (DSA / CHIS Authorising Officer) & Specialist Open Source Unit",
            oversight_body="IPCO & Investigatory Powers Tribunal (IPT)",
            operational_mechanism=(
                "Level 1 overt viewing of public posts requires no DSA; repeated targeted monitoring of a named suspect requires "
                "a Superintendent DSA; deploying a covert officer/profile into a private speeding group requires formal CHIS authorisation."
            ),
            key_threshold_or_safeguard="Unauthorised covert entry into a closed group renders intelligence unlawful and risks evidence exclusion under PACE s.78.",
        ),
    ]


def _northern_ireland_stages(serious_offence: bool, has_laser: bool) -> list[StatutoryStage]:
    offence_statute = (
        "Laser Misuse (Vehicles) Act 2018 s.1 (extends to NI — up to 5 years imprisonment); "
        "Road Traffic (Northern Ireland) Order 1995 Art. 9 (Dangerous Driving)"
        if has_laser
        else "Road Traffic (NI) Order 1995; Highway Code NI Rules 114/226/236; RVLR (NI) 2000; VERA 1994"
    )
    return [
        StatutoryStage(
            stage_number=0,
            stage_name="Citizen Evidence Preservation & PSNI Portal Submission",
            actor="CITIZEN_PUBLIC",
            lawful_for_public=True,
            statutory_authority="Lawful public photography + PSNI Online / Non-Emergency Road Incident Reporting",
            authorising_level="Member of the public (manual review & submission; never auto-submitted)",
            oversight_body="UK GDPR / DPA 2018",
            operational_mechanism=(
                "Preserve original EXIF GPS/timestamps, solar daylight proof, SHA-256 hash, and brief witness description; "
                "submit via https://www.psni.police.uk/contact-us/ (or 999 immediately for active laser-beam danger)."
            ),
            key_threshold_or_safeguard="Citizens have no access to DVA/DVLA keeper records or closed social media groups.",
        ),
        StatutoryStage(
            stage_number=1,
            stage_name="License Plate (VRM) -> Registered Keeper Lookup",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="PNC / DVLA Swansea & DVA Northern Ireland statutory policing gateway + PSNI ANPR Intercept network",
            authorising_level="Authorised PSNI Officer / Roads Policing Unit (DPA 2018 Part 3)",
            oversight_body="ICO, Northern Ireland Policing Board (NIPB) & PSNI Professional Standards",
            operational_mechanism="Resolve NI/GB VRM to Registered Keeper, insurance status, and ANPR corridor sightings (or request ROI VRM check via An Garda Siochana Cross-Border channel).",
            key_threshold_or_safeguard="Post-ICO £750k penalty strict on-premises / air-gapped data governance (zero external cloud egress).",
        ),
        StatutoryStage(
            stage_number=2,
            stage_name="Registered Keeper -> Named Driver Identification",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="Article 177, Road Traffic (Northern Ireland) Order 1981 (NI statutory equivalent of GB s.172)",
            authorising_level="PSNI Fixed Penalty Processing Centre / Investigating Constable",
            oversight_body="Public Prosecution Service for Northern Ireland (PPSNI) & Magistrates' Court",
            operational_mechanism="Serve Article 177 statutory notice requiring the registered keeper to furnish the name and address of the driver at the material time.",
            key_threshold_or_safeguard="Failure to comply with Art. 177 is a standalone criminal offence.",
        ),
        StatutoryStage(
            stage_number=3,
            stage_name="Offence Escalation & Serious-Harm Threshold",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority=offence_statute,
            authorising_level="PSNI Sergeant / Inspector / Chief Inspector (Roads Policing / CID)",
            oversight_body="PPSNI & NI Policing Board",
            operational_mechanism=(
                "Laser attacks from vehicles (Laser Misuse Act 2018) and organised dangerous driving meet the indictable "
                "serious-offence threshold unlocking PACE (NI) digital search warrants and IPA/OPOA production orders."
                if serious_offence
                else "Single lighting infractions proceed via FPN/summons unless pattern intelligence links repeat offenders across districts."
            ),
            key_threshold_or_safeguard="Strict necessity, proportionality, and collateral-intrusion assessment.",
        ),
        StatutoryStage(
            stage_number=4,
            stage_name="Suspect Device Seizure & Forensic Group-Chat Extraction",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="PACE (Northern Ireland) Order 1989 Art. 10 (Warrant), Art. 20/21/22 (Seizure & Computer Data) & RIPA 2000 s.49",
            authorising_level="Lay Magistrate / District Judge (Magistrates' Courts) & PSNI Cyber Crime Centre",
            oversight_body="NI Courts & Tribunals Service / Police Ombudsman for Northern Ireland (PONI)",
            operational_mechanism="Seize suspect handsets on warrant/arrest and perform scoped forensic extraction of WhatsApp/Snapchat/TikTok/Instagram group threads.",
            key_threshold_or_safeguard="Unbroken 5x5x5 intelligence evaluation & certified digital chain of custody.",
        ),
        StatutoryStage(
            stage_number=5,
            stage_name="Compelling Social Media Platforms & Communications Data",
            actor="SPECIALIST_DIGITAL_UNIT",
            lawful_for_public=False,
            statutory_authority=(
                "Investigatory Powers Act 2016 Part 3 (SPOC -> OCDA); PACE (NI) Order 1989 Sch. 1 Production Order; "
                "Crime (Overseas Production Orders) Act 2019 (UK-US Data Access Agreement)"
            ),
            authorising_level="OCDA (IPA metadata) / Crown Court Judge in NI (PACE (NI) Sch. 1 & Overseas Production Order)",
            oversight_body="IPCO & Investigatory Powers Tribunal (IPT)",
            operational_mechanism="Acquire subscriber/IP data via OCDA and compel US social media providers directly via Crown Court Overseas Production Order.",
            key_threshold_or_safeguard="Independent judicial/OCDA sign-off required before any platform disclosure.",
        ),
        StatutoryStage(
            stage_number=6,
            stage_name="Centralized Digital Intelligence & Cross-Border Garda Cooperation",
            actor="SPECIALIST_DIGITAL_UNIT",
            lawful_for_public=False,
            statutory_authority=(
                "RIPA 2000 Part II (DSA / CHIS) + September 2025 McCullough Review Governance + "
                "PSNI–An Garda Siochana Cross-Border Policing Strategy (2025-2027) & UK-EU TCA Part III"
            ),
            authorising_level="PSNI Superintendent (RIPA Authorising Officer) & Centralized Digital Intelligence Team",
            oversight_body="IPCO, NIPB, CJINI & Police Ombudsman for Northern Ireland",
            operational_mechanism=(
                "Per the McCullough Review, district officers CANNOT run ad-hoc covert social-media trawls; "
                "all Level 2-5 OSINT / RIPA DSA / CHIS tasks route through PSNI's Centralized Digital Intelligence Team, "
                "coordinating with An Garda Siochana on cross-border vehicles and border-corridor operations."
            ),
            key_threshold_or_safeguard="Strict McCullough Review centralization + Superintendent RIPA authorisation.",
        ),
    ]


def _ireland_roi_stages(serious_offence: bool, has_laser: bool) -> list[StatutoryStage]:
    offence_statute = (
        "Non-Fatal Offences Against the Person Act 1997 s.13 (Endangerment — up to 7 years imprisonment); "
        "Road Traffic Act 1961 s.53 (Dangerous Driving); Air Navigation and Transport (Amendment) Act 1998 (if aircraft affected)"
        if has_laser
        else "Road Traffic Act 1961 s.52/s.53 (Careless/Dangerous Driving); Road Traffic (Lighting of Vehicles) Regs 1963-2014; S.I. 318/1992"
    )
    return [
        StatutoryStage(
            stage_number=0,
            stage_name="Citizen Evidence Preservation & Garda Traffic Watch Submission",
            actor="CITIZEN_PUBLIC",
            lawful_for_public=True,
            statutory_authority="Lawful public photography + Garda Traffic Watch Online Portal & Witness Statement",
            authorising_level="Member of the public (manual review & submission; never auto-submitted)",
            oversight_body="Data Protection Commission (Ireland) / Irish DPA 2018",
            operational_mechanism=(
                "Preserve original EXIF GPS/timestamps, 30 km/h school-zone context, SHA-256 hash, and witness description; "
                "submit via https://www.garda.ie/en/trafficwatchreport/ (or 999/112 immediately for active laser endangerment)."
            ),
            key_threshold_or_safeguard="Public citizens cannot query the NVDF or access private social media groups.",
        ),
        StatutoryStage(
            stage_number=1,
            stage_name="License Plate (VRM) -> Registered Owner Lookup (NVDF)",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="Garda PULSE / Garda Mobility App -> Department of Transport National Vehicle and Driver File (NVDF) + Garda ANPR",
            authorising_level="Sworn Member of An Garda Siochana (Roads Policing / Local Station)",
            oversight_body="Data Protection Commission (Irish DPA 2018 Part 5 — Law Enforcement Directive) & Fiosrú (Office of the Police Ombudsman)",
            operational_mechanism="Query ROI registration mark in NVDF via PULSE/Mobility App for registered owner name, address, tax/NCT/insurance status, and ANPR alerts.",
            key_threshold_or_safeguard="Every PULSE/NVDF lookup is logged and audited against legitimate law-enforcement purpose.",
        ),
        StatutoryStage(
            stage_number=2,
            stage_name="Registered Owner -> Driver Identity Requirement",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority="Section 107(4), Road Traffic Act 1961 (Statutory Duty of Vehicle Owner to Identify Driver)",
            authorising_level="Sworn Member of An Garda Siochana",
            oversight_body="District Court & Director of Public Prosecutions (DPP)",
            operational_mechanism="Issue statutory s.107(4) demand requiring the registered owner to state whether they were driving at the material time or furnish the driver's name and address.",
            key_threshold_or_safeguard="Refusal or giving false particulars under s.107 is a standalone criminal offence.",
        ),
        StatutoryStage(
            stage_number=3,
            stage_name="Arrestable Offence Escalation Gate",
            actor="SWORN_POLICE_OFFICER",
            lawful_for_public=False,
            statutory_authority=offence_statute,
            authorising_level="Garda Sergeant / Inspector (Galway Roads Policing / Divisional Detective Unit)",
            oversight_body="DPP & District/Circuit Criminal Court",
            operational_mechanism=(
                "Laser-beam attacks on drivers/road users (s.13 NFOAPA 1997 Endangerment — 7-year maximum) and serious "
                "dangerous driving / organised street-racing meet Ireland's 'arrestable offence' (>= 5 years) threshold unlocking judicial search & production orders."
                if serious_offence
                else "Summary lighting/speeding offences proceed via Fixed Charge Notice / District Court summons unless linked to arrestable endangerment."
            ),
            key_threshold_or_safeguard="Irish judicial production & surveillance orders strictly require an arrestable / serious offence threshold.",
        ),
        StatutoryStage(
            stage_number=4,
            stage_name="Suspect Device Seizure & Section 15 Production Orders",
            actor="JUDICIAL_AUTHORITY",
            lawful_for_public=False,
            statutory_authority=(
                "Section 10, Criminal Justice (Miscellaneous Provisions) Act 1997 (District Court Search Warrant) & "
                "Section 15, Criminal Justice Act 2011 (District Court Order to Produce Documents/Electronic Data & Passcodes)"
            ),
            authorising_level="Judge of the District Court (upon sworn information from a Garda Sergeant/Inspector+)",
            oversight_body="Courts Service of Ireland & Garda National Cyber Crime Bureau (GNCCB)",
            operational_mechanism=(
                "Execute District Court search warrant to seize suspect mobile phones and/or serve a Section 15 CJA 2011 "
                "order compelling production of electronic records/access to uncover E2EE WhatsApp/Snapchat/Instagram group chats."
            ),
            key_threshold_or_safeguard="Strict judicial oversight and constitutional proportionality (Article 40.5 / privacy rights).",
        ),
        StatutoryStage(
            stage_number=5,
            stage_name="Compelling Social Media Platforms (Irish Retention Act + EU e-Evidence Regulation)",
            actor="JUDICIAL_AUTHORITY",
            lawful_for_public=False,
            statutory_authority=(
                "Communications (Retention of Data) Act 2011 as amended by the 2022 Amendment Act (Judicial Authorisation); "
                "EU e-Evidence Regulation (EU) 2023/1543 (European Production & Preservation Orders — directly applicable in EU from August 2026)"
            ),
            authorising_level="District Court / High Court Judge (Retention Act 2022 & EU European Production Order)",
            oversight_body="Designated High Court Judge (Oversight), DPC & EU Judicial Authorities",
            operational_mechanism=(
                "Serve a judicial European Production Order (EPO) or Preservation Order directly on EU legal representatives "
                "(e.g. Meta Platforms Ireland, TikTok Technology Ireland, Google Ireland, Snap EU) with mandatory 10-day "
                "(or 8-hour emergency) compliance deadlines for subscriber, traffic, and non-E2EE stored content/group metadata."
            ),
            key_threshold_or_safeguard="Prior judicial authorisation mandatory following CJEU Dwyer/SpaceNet rulings; severe GDPR/e-Evidence fines on non-compliant platforms.",
        ),
        StatutoryStage(
            stage_number=6,
            stage_name="Covert Surveillance & Cross-Border PSNI Cooperation",
            actor="SPECIALIST_DIGITAL_UNIT",
            lawful_for_public=False,
            statutory_authority=(
                "Criminal Justice (Surveillance) Act 2009 (Judicial Authorisation); "
                "Criminal Justice (Mutual Assistance) Act 2008; PSNI–An Garda Siochana Cross-Border Policing Strategy (2025-2027); UK-EU TCA Part III"
            ),
            authorising_level="Judge of the District Court (2009 Act) & Garda Superintendent+ / Cross-Border Roads Policing Liaison",
            oversight_body="High Court Designated Oversight Judge, Fiosrú & Policing and Community Safety Authority (PCSA)",
            operational_mechanism=(
                "Covert monitoring requires District Court judicial authorisation under the 2009 Act; cross-border NI-plated "
                "vehicles or offenders crossing between Galway/Donegal/Louth and NI (Bangor/Belfast/Newry) are coordinated via the 2025-2027 Cross-Border Policing Strategy & UK-EU TCA Part III."
            ),
            key_threshold_or_safeguard="Strict judicial warranting + statutory oversight by designated High Court Judge.",
        ),
    ]


def build_statutory_investigation_roadmap(
    jurisdiction_code: str,
    offence_types: list[str] | None = None,
    *,
    cross_border: bool = False,
) -> dict[str, Any]:
    """Build the full 7-stage statutory Plate -> Social Media Group roadmap for UK-ENG, UK-NIR, or IE."""
    norm_j = _normalize_jurisdiction(jurisdiction_code)
    offences = [o.upper() for o in (offence_types or [])]
    has_laser = "LASER_POINTER_FROM_VEHICLE" in offences
    serious = bool(set(offences) & SERIOUS_ESCALATION_OFFENCES)

    if norm_j == "UK-NIR":
        force = "Police Service of Northern Ireland (PSNI)"
        stages = _northern_ireland_stages(serious_offence=serious, has_laser=has_laser)
    elif norm_j == "IE":
        force = "An Garda Síochána"
        stages = _ireland_roi_stages(serious_offence=serious, has_laser=has_laser)
    else:
        force = "Metropolitan Police Service / England & Wales Territorial Forces"
        stages = _england_wales_stages(serious_offence=serious, has_laser=has_laser)

    return {
        "jurisdiction_code": norm_j,
        "receiving_police_force": force,
        "offence_types": offences,
        "serious_digital_escalation_threshold_met": serious,
        "laser_pointer_offence_flagged": has_laser,
        "cross_border_psni_garda_strategy_2025_2027_applicable": cross_border or norm_j in {"UK-NIR", "IE"},
        "public_citizen_stops_at_stage": 0,
        "osint_ceiling_enforced": True,
        "stages": [s.to_dict() for s in stages],
    }


__all__ = [
    "SERIOUS_ESCALATION_OFFENCES",
    "StatutoryStage",
    "build_statutory_investigation_roadmap",
    "classify_witness_description_offences",
]
