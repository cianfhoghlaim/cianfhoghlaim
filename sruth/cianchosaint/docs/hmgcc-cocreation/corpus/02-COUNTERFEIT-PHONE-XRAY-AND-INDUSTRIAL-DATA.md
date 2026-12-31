# 02 — Counterfeit Phone X-Ray Datasets, Threat Signatures & Industrial OSINT Sources

> **Sources Synthesised (Local Offline Extraction from `stedding/hmgcc/`):**
> 1. `Counterfeit Phone X-Ray Datasets.pdf` (32 pages, 159 references — *Open-Source Datasets, Hardware Anomaly Signatures, and Schematic Intelligence for the HMGCC Counterfeit Phone Finder Bid*)
> 2. `Industrial%20Data%20Sources%20for%20Project.pdf.pdf` (15 pages, 89 references — *Strategic Acquisition of Open-Source Intelligence for the Characterization of Industrial Control Systems*)

---

## 1. Freight Scanner Physics, File Formats & Resolution Regime

A decisive feasibility differentiator in Stage 2 (*"Are there key technical risks overlooked?"*) is calibrating detection models to **high-throughput mail and freight scanner physics** (`0.2–0.5 m/s` conveyor speed) rather than laboratory micro-CT:

| Scanner Tier | Representative Hardware | Spatial / Voxel Resolution | Wire / Feature Detectability | Native Formats | Implication for HMGCC Scope |
|:--|:--|:--|:--|:--|:--|
| **2D Dual-Energy Parcel Tunnel** | Smiths Detection `HI-SCAN 6040C` / `6040aTiX` (`160 kV` tube, `HiTraX` electronics, `VIEW:X` workstation) | `0.5–1.0 mm` spatial line-pair pitch | `39–41 AWG` (`0.07–0.09 mm`) bare Cu wire uncluttered; degrades to `30–36 AWG` behind Al plates | **`.HIF`** (Heimann Image Format: lossless 12-bit / `4,096` grey levels + `Z_eff` HI-MAT organic orange vs inorganic blue/green material channels) + `TIFF`/`BMP`/`JPEG` via `OTS-LINK` | Resolves all macro sub-assemblies (`1.5–96.5 mm`), flying wires, shield cans, coils & implants; does **not** resolve `50–75 µm` HDI traces or bare IC markings. |
| **3D Volumetric Security CT** | Smiths `HI-SCAN 10080 XCT`, Imatron `C-300`, Astrophysics MV CT | `0.98 × 0.98 × 1.2 mm` (`1.291 mm³` voxels) to `1.5–2.0 mm` slice spacing | Resolves occluded multi-layer device silhouettes, connector shells (`~12 mm`) & thickness shims in 3D | **NEMA `DICOS` (`.dcs`)** (`NEMA IIC 1 v04-2023`, security CT adaptation of DICOM with `0–32,767 MHU` attenuation) | Parse natively via pure-Rust **`dicos.rs` v2.0+** (lossless 16-bit JPEG-2000, JPEG-LS, JPEG-LI, RLE codecs + `roxel` WebGPU volume viewer). |
| **Laboratory Industrial Micro-CT** | Nikon `XT H 225 ST 2x`, Lumafield `Neptune` (`130 kV` microfocus) | `~30 µm` (`0.03 mm`) voxel pitch | BGA solder balls, bond wires, silicon die stacks, anode/cathode overhang | Lossless 16-bit `TIFF` / `PNG` slice stacks | Too slow for mail hubs; explains why HMGCC explicitly placed **individual ICs, capacitors, and resistors out of scope**. Use strictly as synthetic CAD reference ground truth. |

---

## 2. Strict IP Provenance Partition: Deliverable Royalty-Free vs Benchmark-Only Datasets

> [!CAUTION]
> **The HMGCC Royalty-Free Handover Trap:** `78b7c162` mandates handing over **both the software prototype and the training dataset in an open format with a royalty-free licence for internal government use** under a commercial Cranfield University contract (with dual-use commercial exploitation encouraged). Almost all famous airport-baggage X-ray datasets (`HiXray`, `LDXray`, `PIDray`, `SIXray`, `GDXray`) carry **Non-Commercial (`CC BY-NC`) or Academic Research-Only** restrictions. Repackaging `CC BY-NC` scans into the handed-over training dataset creates a fatal IP breach.

Every dataset source in `sruth/cianchosaint` is therefore enforced through a hard boolean gate (`deliverable_to_hmgcc: bool`):

### 2.1 Zone-Deliverable Training & Handover Corpus (`deliverable_to_hmgcc = True`)

| Source / Generator | Scale & Modality | Licence | Role in Delivered Royalty-Free HMGCC Dataset |
|:--|:--|:--|:--|
| **`gVirtualXRay` (`gVXR` / `SimpleGVXR` / `WebCT`) + `TIGRE` / `ASTRA`** | Unlimited 2D multi-energy (`160 kV` Beer-Lambert `I = I0 * exp(-sum(mu(E,Z)*x))`) & 3D cone-beam CT reconstructions from permissive `.STL`/ECAD meshes | **BSD 3-Clause** (`gVXR`, confirmed current software licence superseding 2017 Inria note); permissive open-source (`TIGRE`/`ASTRA`) -> `generated_royalty_free` | **Primary Deliverable Generator:** Explicitly authorised by Essential Requirement #2 (*"You can use synthetic renderings for part of it"*). Renders genuine flagship/mid-range phone baselines + procedural counterfeit/implant mutations with Gaussian/Poisson detector noise, arbitrary angles, and parcel occlusion. |
| **`COMPASS-XP`** (Griffin, Caldwell & Andrews, UCL; Zenodo `2654887`) | `11,568` images (`1,928` poses × `501` everyday commerce items × `6` modalities: RGB + Low-E, High-E, Density, Colour & Greyscale X-ray; `5.9 GB`) | **CC BY 4.0** | **Deliverable Real Dual-Energy Calibration Corpus:** Calibrates real scanner dual-energy `Z_eff` colour stripping, detector noise curves, and benign parcel background clutter. |
| **`FICS PCB X-ray` & `FPIC`** (Univ. of Florida / DELVer) | 3D X-ray CT inter-layer slice stacks & raw 2D PCB X-ray projections of 4- and 6-layer populated/bare circuit boards | **CC BY 4.0** | **Deliverable Real Electronics Radiograph Corpus:** Grounds feature extractors on authentic multi-layer copper trace, shield-can, and solder attenuation distributions. |
| **`Zenodo 21700 Li-Ion EDDT`** (Zenodo `23320488`, Oct 2026) | Cross-sectional Energy-Dispersive X-ray Diffraction Tomography of commercial lithium-ion battery cells | **Open Access (Zenodo permissive)** | **Deliverable Battery Density Reference:** Calibrates genuine wound/pouch Li-ion cell attenuation profiles against counterfeit cells. |
| **Permissive 3D CAD / Parametric OEM Baselines** | Filtered Sketchfab (`CC0` / `CC BY 4.0` from `600k+` models), Fairphone official PCB schematics, Apple Accessory Design Guidelines, post-180d FCC Internal Photos | **CC0 / CC BY 4.0 / Factual Mechanical Specs** | **Deliverable Geometric Seeds:** Legal 3D mesh inputs into `gVirtualXRay` (strictly excluding `CC BY-NC` GrabCAD/Printables/iFixit raw assets). |

### 2.2 Benchmark-Only / Non-Deliverable Evaluation Reference (`deliverable_to_hmgcc = False`)

| Restricted Dataset | Scale & Relevant Classes | Restrictive Licence | Permitted Internal R&D Use (NEVER Handed Over) |
|:--|:--|:--|:--|
| **`HiXray`** (`askarikzm/hixray-security-xray`) | `45,364` dual-energy scans, `102,928` boxes across 8 classes (`Mobile_Phone`, `Laptop`, `Tablet`, `Portable_Charger`) + `5,175` battery boxes (`2,250` scans) | **CC BY-NC 4.0 / Research-Only** | External academic zero-shot detector benchmark only (blocked from training export). |
| **`LDXray` & `DualXrayBench`** (CVPR 2026) | `146,997` paired orthogonal top/side dual-view X-ray scans + VLM captions (`Mobile Phone`, `Laptop` under contact occlusion) | **Academic Research Benchmark** | Multi-view unfavourable-angle evaluation protocol reference only. |
| **`PIDray`, `PIXray` & `CLCXray`** | `124,486` images (`47,677` pos / `76,809` neg; `Easy`/`Hard`/`Hidden` tiers) in `PIDray`; `5,046` in `PIXray` | **Research-Only / Non-Commercial** | Occlusion-tier benchmark protocol design only. |
| **`SIXray` & `GDXray`** | `1,059,231` subway scans (`8,929` pos) in `SIXray`; `19,407` mono-energy greyscale scans (`8,150` baggage) in `GDXray` | **Research / Education Only** | Extreme class-imbalance false-positive rate reference only. |
| **`ALERT CT (TO4 & Segmentation)`** (Northeastern Univ. / DHS) | `188` full 3D CT suitcase volumes + `30+` segmented bags (`512×512×~800`, `1.291 mm³` voxels) | **DHS Public Research Dataset** | Volumetric 3D CT segmentation pipeline stress-testing only. |
| **`Glimpse 1,000+ Battery CT`** (Figshare `25330501`) | `1,015` high-res Nikon 3D CT slice stacks across 7 commercial Li-ion/Na-ion pouch/prismatic/cylindrical cells (`400–500` cells/batch) | **CC BY-NC-SA 4.0** | Statistical batch-to-batch genuine cell tolerance calibration (`sigma` bounds) without redistributing images. |
| **`Lumafield Scan of the Month` & `iFixit` Teardowns** | 130 kV CT web showcases (fake AirPods/MagSafe, iPhone Duo, Razr 2026, Hak5 O.MG Cable); step-by-step repair photos | **Proprietary showcase** (Lumafield) / **CC BY-NC-SA** (iFixit) | Engineering visual verification of counterfeit tells; never scraped into handed-over training files. |
| **`Bria FIBO / FIBO-Edit` Clutter Renders** | JSON-controlled 8B DiT synthetic parcel clutter images | **`bria-fibo` Non-Commercial base licence** | Keep out of handed-over dataset unless separate commercial Bria licence is procured; use `gVXR` + `COMPASS-XP` instead. |

---

## 3. Pre-Scan Hardware Anomaly Taxonomy (Macro-Topological Regime `1.5–96.5 mm`)

### 3.1 Five Counterfeit Smartphone Structural Tells

1. **Dummy Plastic Camera Barrels:** Knockoff flagships (e.g. fake iPhone 15/16 Pro Max) mimic a triple-lens exterior island while housing a single legacy `~1.3 MP` sensor and **two hollow radiolucent plastic filler rings** — completely missing high-density 3D sensor-shift OIS voice-coil motors, multi-element glass stacks, and folded `5×` Tetraprism optics.
2. **Unconnected High-Z Steel Ballast Plates:** Featureless, uniform high-attenuation steel/heavy-metal slabs glued inside plastic housings to mimic authentic gram heft — lacking trace routing, shield-can perforations, or fasteners.
3. **Missing MagSafe Magnet Arrays & Inductive Coils:** Back glass prints a cosmetic wireless-charging motif, but the circular segmented **MagSafe rare-earth magnet ring** and **spiral copper Qi/NFC winding** over the battery are absent.
4. **Generic Rectangular Pouch Batteries in Custom Cavities:** Cheap rectangular Li-ion pouch cells crammed into cavities engineered for **L-shaped batteries** (iPhone X/XS+) or **rigid stainless-steel battery enclosures** (iPhone 16 Pro), leaving perimeter air gaps, irregular anode/cathode overhang, and shifted/counterfeit BMS protection PCBs.
5. **Sparse Non-Stacked Knockoff PCBs & Wrong Fasteners:** Large, low-copper-density single-layer/non-stacked generic boards with empty regions, crooked flex ribbons, and commodity Phillips screws instead of `~66` Pentalobe/tri-wing/T2 Torx fasteners and ultra-dense stacked HDI Apple/Samsung mainboards.

### 3.2 Physical Security-Bypass Interposers & Malicious Implants (Myth vs Physics)

- **Why Console-Style "Jailbreak Modchips" Do Not Exist on Modern Phones:** Modern mobile SoCs enforce cryptographic PKI boot chains and paired peripheral authentication (Apple Secure Enclave + System Configuration pairing for Touch ID/Face ID TrueDepth; Samsung Galaxy battery authentication silicon). Wiring a modchip onto an encrypted bus cannot forge cryptographic keys.
- **Three Real Physical Tampering & Implant Vectors:**
  1. **Inline Serialization-Spoofing "Tag-On" Flexes & `R-SIM 17/18` Interposers:** Aftermarket repair flexes inserted inline beneath display/battery board-to-board brackets to spoof serialized battery/screen telemetry (producing a folded flex loop + micro-IC anomaly near connectors), and thin `R-SIM` flexible interposer films under physical SIM cards (note: bare `R-SIM` dies inside metal SIM cages sit near/below freight resolution).
  2. **Malicious Field-Replaceable Unit (FRU) Trojans & EM Fault-Injection Coils:** Documented by Shwartz et al. (*Shattered Trust*, USENIX WOOT '17) and USENIX Security '25 PCB analyses — trojanised replacement touchscreens, NFC readers, or wireless-charging assemblies embedding an extra MCU/interposer on flex ribbons to inject phantom touches or exploit kernel peripheral drivers, plus concealed `~1.1 cm` wound copper **electromagnetic fault-injection (EMFI) coils** positioned over SoC shield cans to glitch ARM TrustZone.
  3. **Implanted Charging Cables (`Hak5 O.MG Cable` Gen 1 / Elite Gen 3):** Weighs `22 g` in an ordinary USB-C or Lightning cable (`12.05 × 6.30 mm` plug envelope) while packing an **ESP32-class wireless MCU, stacked secondary flash/die, and 2.4 GHz Wi-Fi antenna** inside the overmoulded connector hood (injecting `890 keys/sec` or logging `650k` keystrokes; resolvable via anomalous high-density IC + antenna trace inside the connector shell).

### 3.3 Targeted Optical, Laser & Ultrasonic Modifications (Hardware vs Software Reality)

| Threat / Modification Class | Software-Only or Physical Hardware? | Internal Physical Signature & Dimensions | Freight X-Ray / 3D CT Detectability |
|:--|:--|:--|:--|
| **Covert Side-Rail IR Spy Cameras** (*"Poker Analyzer"* / Black-Screen Spy Phones — Elie Bursztein teardowns) | **Physical Hardware + Custom C Kernel Driver** | Relocated/added focus-free `1/4-inch` (`6.35 mm`) CMOS camera (IR-cut filter removed) milled along the narrow side edge or dummy bottom speaker grille (e.g., cosmetic iPhone 7 second grille) + **triad of `5 mm` `850 nm` IR LEDs** (`HIRB5-43G-C`) + controller IC + secondary RF/BLE transceiver & flying wires. | **High:** Unmistakable lens barrel, 3 LED lead-frames, and parasitic wire harness along perimeter rail where genuine CAD shows solid frame/antenna keep-out. |
| **UV Currency LEDs, `1.2 km` Laser Rangefinders & `100–220 lm` DLP Projectors** | **Physical Hardware** | Shanzhai discrete UV LEDs (Bunnie Huang); collimated `1.2 km` laser rangefinder modules (`Ulefone Armor 35 Pro`); `100–220 lm` 720p–2K DLP optical engine + cooling fan + `11,600–23,800 mAh` multi-cell battery expanding chassis to `31.9 mm` (`8849 Tank 2–5 / Tank X`). | **High / Unmistakable:** Extra optical collimator outside stock TrueDepth/LiDAR zones or massive optical block + double-thick battery stack contradicting parcel manifest. |
| **Audible Sound / Fake "Audio Jammer" Apps (`< 20 kHz`)** | **Software-Only** | Uses stock micro-speakers (e.g. `260 Hz` water-ejection or white noise); stock transducers mechanically roll off above `20 kHz`. | **None (Benign Hardware):** Zero X-ray structural divergence from genuine phone. |
| **Silent Ultrasonic MEMS Microphone Jammers (`23–260 kHz`, centred `25–33 kHz`)** | **Physical Hardware Mandatory** | Saturates nearby MEMS mic diaphragms (`85–120 dB SPL`) via non-linear demodulation (`arXiv:1904.08490`). Requires **dedicated `25/33 kHz` ultrasonic transducer arrays** (e.g., `3×3` 9-transducer grid; standalone modules `95 × 55 × 23 mm`, `80–91 g`) + **high-current wound-copper LC resonant tank boost coils**. | **High:** Dense circular piezo/ultrasonic cans + high-Z toroidal/wound copper inductor coils cast sharp metallic shadows inside modified shells or battery cases. |

---

## 4. Cross-Manufacturer Variance & Legitimate Schematic Intelligence

### 4.1 Apple Generational Landmarks vs Android ODM Platform Sharing

- **Apple Vertical Determinism (plus 2 Whitelisted Factory Variants):** Genuine iPhones have deterministic CAD topologies across generations:
  - *iPhone 6s/7/8:* Planar PCB (`57.25 × 96.54 × 0.84 mm` on 6s), rectangular pouch (`6.96–10.28 Wh`), Touch ID button, Qi coil added on 8.
  - *iPhone X/XS/XR:* **L-shaped battery** (`X/XS`) vs rectangular pouch (`XR`), compact stacked HDI PCB, stainless-steel (`X/XS`) vs Al (`XR`) frame attenuation, TrueDepth Face ID debut.
  - *iPhone 12/13/14:* Radial **MagSafe magnet ring** (`12+`), Pro triple-camera + LiDAR vs dual-camera.
  - *iPhone 15 Pro / 16 / 16 Pro / 17:* **Grade 5 Titanium** perimeter rail (`163 × 77.6 × 8.25 mm` on 16 Pro Max), USB-C, folded **5× Tetraprism** telephoto (`15 Pro Max` / `16 Pro`), **rigid stainless-steel battery housing** (`16 Pro`), laser-welded Camera Control (`16`), STMicro TrueDepth IR redesign (`17`), dual-body `Foldable Duo` (2026).
  - *Mandatory Whitelisted Factory Variants (avoid false positives):* (a) **US eSIM-only SKUs** (`iPhone 14/15+`) omitting the physical metal SIM reader present on UK/EU boards; (b) **Multi-sourced components** (Micron vs Samsung NAND/DRAM, Murata vs USI RF modules) that preserve macro-board silhouettes.
- **Android Tier-1 In-House vs the "ODM Second Degree of Separation":**
  - *In-House Designs:* **Google Pixel** (`6a`–`9+` full-width horizontal rear camera bar), **Samsung Galaxy** (`S` flagships & `A55 SM-A556B` vertical linear camera array + rectangular glued cells with statistical batch tolerance calibrated via `Glimpse`), and **Fairphone** (`FP3/4/5/Gen 6` modular screw-mounted sub-assemblies, e.g., `91.3 × 46.8 × 6.5 mm` FP4 battery).
  - *ODM Platform Sharing (**Huaqin, Wingtech, Longcheer, CNCE, TINNO**):* Budget/mid-range phones across different retail brands frequently share identical ODM reference PCBs (or re-badge cheap handsets under fraudulent origin claims, as exposed in a June 2026 CT teardown of a "$499 Made-in-USA" phone built on a 2024 Chinese board). Our verifier therefore cross-checks **X-ray-detected internal hardware platform family against the declared customs manifest make/model**.

### 4.2 Four Legitimate Schematic & Dimensional Sources (Trusted Research Compliant)

1. **Apple Official `Accessory Design Guidelines for Apple Devices` (R20/R21+, `developer.apple.com/accessories/`):** Free CAD-grade dimensional drawings, camera bump envelopes, USB-C/Lightning keep-outs, `<=1.5 mm` acoustic port tolerances, and MagSafe magnet ring geometry.
2. **OEM Official Self-Service Repair Manuals (`support.apple.com`, `support.google.com/pixelphone`, `samsung.com`):** Public ~93-page PDFs (`iPhone 12`–`17 Pro`, `Pixel 6a+`, `Galaxy A55`) providing scaled orthographic internal views, exploded part silhouettes, and exact screw maps.
3. **Fairphone Official Circularity Archive (`fairphone.com`):** Full official electrical PCB schematics, component placement maps, and physical module dimensions for `Fairphone 3, 4, 5, and Gen 6`.
4. **US FCC Mandatory Equipment Authorization Disclosures (`47 CFR §§ 0.457/0.459` & `KDB 726920 D01` 180-Day Rule):** While electrical schematics receive Permanent Confidentiality, **FCC denies permanent confidentiality for consumer handset Internal Photos** (unless potted in destructive epoxy). Short-Term Confidentiality expires at **retail marketing launch or a hard 180-day ceiling**, unlocking high-resolution scaled top/bottom bare-PCB and internal assembly photographs for virtually every commercial Apple and Android model on `apps.fcc.gov`. *(Grey-market leaked `.brd` boardview dump sites such as `mobile-manuals.com` are strictly prohibited under NPSA/NCSC Trusted Research hygiene.)*

---

## 5. Multi-Challenge Industrial Control Systems (ICS) & British-Isles HTR Corpus (`Industrial Data Sources for Project.pdf`)

For cross-challenge reuse (powering both industrial hardware forensics and the *Smart personal assistant for security researchers* domain), `Industrial Data Sources for Project.pdf` catalogues five additional open intelligence pillars — all subject to `sruth/cianchosaint`'s strict `osint_allowlist.yaml` URL gate before automated DLT ingestion:

1. **UK & Global Machine Tool & Additive Manufacturing Archives:**
   - `Lathes.co.uk` (`25,000+` pages, `257,000+` images of British Boxford, Colchester, Harrison, Myford & global machine tools, belt/spindle/wiring specs) and `Ostia Tools` (UK/Ireland PDF manuals + **Standard Metric Accuracy Charts**, e.g., Colchester Bantam `0–0.01 mm` spindle runout & `0–0.02 mm` cross-slide tolerances for sabotage/wear cross-checking).
   - Global schematic libraries: `CPMFab` (`5,000+` manufacturers), `Machinery Support / MCSPT` (`750,000+` electrical/hydraulic/pneumatic schematics), and `VintageMachinery`.
   - **Additive Manufacturing (direct Alicia use-case match):** UK **Renishaw `RenAM 500`** laser powder-bed fusion (`TEMPUS` architecture, inert-gas/sieve-mesh safety & laser calibration vectors), `Desktop Metal` (`2,000+` KB articles), `Stratasys`, `Airwolf 3D`, `Lincoln Electric` WAAM (`Invar`, `316LSi`, `Alloy 625`), **Irish Manufacturing Research (`IMR`)** (`RenAM 500M` / `Carbon 3D M2` case studies), and US DoD / USMC expeditionary AM digital-thread guides.
2. **Pre-Labelled Mechanical CV & Synthetic Defect Datasets:** Roboflow Universe (`Mechanical Parts` & `Machine Parts` in YOLO/COCO/VOC — per-dataset licence check required), **Fraunhofer IIS** (`3D Printer` 9-parameter strength, `Bearing` 2,000 RPM run-to-failure, `Bosch` 1M+ assembly-line QC variables), **Purdue University** (`58,000+` 3D TraceParts models for pose-invariant visual search), `syntheticAIdata` (3D-rendered board fractures/pin misalignments), and `Awesome Industrial Datasets` (`170+` repositories including `Kolektor Surface-Defect`, `AI4I 2020`, `Skoltech Anomaly Benchmark`).
3. **Component Datasheets, Open ECAD & ICS Cyber-Physical Telemetry:** `Alldatasheet` (`50M+` semiconductor PDFs), `Octopart` / `Supplyframe` (structured BOM + 3D ECAD footprints), Hugging Face **`bshada/open-schematics`** (tens of thousands of open KiCad designs), `IEC 60617` / `ANSI/IEEE 315` Eaton/Siemens ladder-logic guides, **`HAI`** (Hardware-in-the-Loop thermal/hydro ICS cyberattack dataset), **`ICS-Flow`** (`25M+` packets across reconnaissance/DDoS/FDI/MitM), and **ORNL / UAH** electric-grid synchrophasor & gas-pipeline attack logs.
4. **British-Isles Handwritten Text Recognition (HTR) for Annotated Schematics:**
   - **English Technical & Historical Cursive:** Transkribus **`The English Eagle`** (`8.3% CER`, `3.8M+` validation words across 17th–20th c. British hands), **`CENSUS-HWR`** (`~70,000` enumerators preventing writer overfitting), UK National Archives **`PROB 11`** & annotated railway/munitions plans, and **`GoodNotes GNHK`** camera-captured unconstrained notes.
   - **Irish, Scottish Gaelic & Bilingual Code-Switching:** UCD **`National Folklore Collection`** (`2,400+` bound handwritten volumes rich in Irish-English lenited technical loanwords), **`An Gaodhal`** bilingual multiscript OCR/HTR corpus (**Cló Gaelach + Roman script** on the same page, directly addressing HMGCC's multilingual & cultural-bias desiderata), and Ireland's **`Virtual Treasury`** / 1901 & 1911 Census ground-truth pairs.
5. **Dynamic Component Catalogs, Secondary Auctions & Technician Forums (Zone A Pre-Deployment Only):** `RS Components UK` (datasheets, 3D CAD, RoHS material ontologies), `WDS Components` (`55,000+` mechanical parts), `Wilson Publications` (exploded parts diagrams), degraded/field-modified machinery imagery (`Machinery Trader UK`, `BPI Auctions`, `Euro Auctions`, `Brown & Co`), and technician troubleshooting heuristics (`UK Automation Forum`, `/r/PLC`, `Mig-Welding UK`).
