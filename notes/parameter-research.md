# Week 1 Parameter Research — Literature-Grounded Values for `assumptions.md`

*Prepared in Claude chat, July 2026. Hand-off document for the Claude Code
session that drafts `docs/assumptions.md`. All values below are for the
LITERATURE-GROUNDED column of the plan's sourcing discipline; scenario
severities remain scenario assumptions per PLAN v4.1.*

*Note on wavelength: some cited values are C-band (1550 nm) where O-band
(1310 nm) data was thinner; these are marked. For a behavioral model this is
acceptable — state in assumptions.md that magnitudes are representative of
silicon photonics platforms generally, with O-band values used where
available.*

---

## 1. Photodetector responsivity (Ge-on-Si waveguide PD, 1310 nm)

- Best-in-class waveguide Ge p-i-n: **0.93 A/W at 1310 nm** (0.74 A/W at
  1550 nm), −1 V bias. [Ref 1]
- Ge-on-insulator PDs: **0.9 A/W at 1310 nm** (0.5 A/W at 1550). [Ref 2]
- Normal-incidence Ge p-i-n without AR coating: 0.6 A/W at 1310 nm; ~0.98
  A/W predicted with coating. [Ref 3]

**Model nominal:** R_PD = **0.85 A/W** (μ).
**Suggested good-die spread:** normal, σ ≈ 5% of nominal (die-level), with a
small wafer-level shift component. Justification: responsivity varies with
Ge thickness/coupling taper geometry; wafer-scale Si thickness uniformity is
sub-1% 3σ on modern 300 mm platforms [Ref 8], so single-digit-% total spread
is a defensible scenario.
**F4 severity scenarios:** mild −10%, moderate −20%, severe −50%
(scenario assumptions, not measured defect data).

## 2. Photodetector dark current (Ge-on-Si, ~−1 V)

Literature spans ~3 orders of magnitude depending on device generation and
geometry:
- Best-in-class: **2.5–4 nA at −1 V** (waveguide Ge p-i-n, imec). [Ref 1]
- GOI mesa PD: 2.5 nA at −1 V (10 µm mesa). [Ref 2]
- Older/normal-incidence devices: ~200 nA at 2 V. [Ref 3]

**Model nominal:** I_dark = **10 nA** at test bias (representative of a good
production device, mid-range between best-in-class and older platforms).
**Suggested good-die spread:** LOGNORMAL (dark current is
multiplicative-defect driven and strictly positive; spans decades in
literature), geometric σ such that ±1σ covers roughly 5–20 nA. Strong
temperature dependence [Ref 4] justifies putting a temperature coefficient
at run/wafer level rather than pure die-level noise.
**F5 severity scenarios:** mild 5×, moderate 20×, severe 100× nominal.
(Consistent with the orders-of-magnitude range seen across
defective/degraded devices in literature.)

## 3. Input coupling loss (grating coupler, vertical probe)

- Foundry-typical GC: **~3 dB insertion loss, ~30 nm 1-dB bandwidth**
  (stated as the standard foundry offering vs. SOTA). [Ref 5]
- SOTA research GCs reach sub-1 dB [Ref 5, Ref 6], but the model should use
  foundry-typical, since wafer test uses standard PDK couplers.
- Wafer-level variation datapoint: 2D GCs on a BiCMOS platform show
  **±1.2 dB variation across a wafer** (C-band). [Ref 7]
- Per-touchdown alignment sensitivity: conventional GCs have ~1-dB excess
  loss tolerance of roughly **±2–2.5 µm** lateral misalignment; a
  bidirectional GC design shows 0.7 dB excess within ±2 µm (measured).
  [Ref 9] Probe-station repeatability of a few hundred nm to ~1 µm therefore
  maps to a few tenths of a dB per touchdown.

**Model nominal:** T_coupler ≡ −**3.0 dB**.
**Suggested decomposition (matches hierarchical model):**
- Wafer-level (fabrication): normal in dB, σ ≈ 0.4 dB (from the ±1.2 dB
  wafer-range datapoint [Ref 7]).
- Die-level per-touchdown (alignment): normal in dB, σ ≈ 0.2–0.3 dB
  (from the misalignment-tolerance curves [Ref 9] and sub-µm prober
  repeatability).
This decomposition is important: it is exactly the variation Architecture B
should cancel, and its two-level structure is what makes the A/B comparison
non-trivial.

## 4. MZM parameters (carrier-depletion silicon MZM)

- Modulation efficiency: **VπL ≈ 1.4–2.6 V·cm** across depletion-mode
  demonstrations [Refs 10, 11, 12]. For a ~2 mm phase shifter this gives
  Vπ ≈ 7–13 V; choose model Vπ = **8 V** (or scale L to taste — the model
  only needs one consistent Vπ).
- On-chip insertion loss: **1.9–6.5 dB** range across designs [Ref 10];
  model nominal T_modulator(peak) ≡ −**4 dB**.
- Extinction ratio: dynamic ER at speed is 6–13 dB across cited
  demonstrations [Refs 10, 12, 13]. NOTE: our test is a slow (quasi-static)
  bias sweep, where ER is limited by MZI arm amplitude imbalance rather
  than drive swing; static ER is typically substantially higher than
  dynamic. Treat static ER as a scenario parameter: nominal **20 dB**
  (modulation depth m ≈ 0.98 in the transfer function below), flagged as a
  scenario assumption with the dynamic literature values cited as context.
**F2 severity scenarios:** ER degraded to 15 / 10 / 6 dB
(mild/moderate/severe).
**F3 severity scenarios:** bias-point displacement of 5% / 10% / 25% of Vπ.

**Recommended transfer function (behavioral, imbalanced-MZI form):**

```
T_modulator(V) = T_IL · (1 + m·cos(π·(V − V0)/Vπ + π)) / 2
```

- T_IL = peak transmission (−4 dB nominal)
- m = modulation depth ∈ (0,1); static ER = (1+m)/(1−m)  → m = 0.98 ≈ 20 dB
- V0 = quadrature/bias operating point; F3 shifts V0
- F2 reduces m
- The +π places V = V0 at maximum transmission; adjust convention as
  preferred, but document it in assumptions.md and keep one convention
  everywhere.

## 5. Waveguide propagation loss (220 nm SOI strip)

- Modern 300 mm platform, measured with spread: **0.45 ± 0.12 dB/cm**
  (wires; the ± here is a measured distribution — directly usable). [Ref 8]
- Historical/typical range for strip waveguides: 1–5 dB/cm, <1 dB/cm with
  smoothing. [Ref 14]
- Ultra-low-loss wide waveguides: 0.065–0.1 dB/cm (not representative of a
  standard single-mode monitor path). [Ref 15]

**Model nominal:** α = **1.5 dB/cm** (conservative O-band strip on a
standard platform), monitor-path length ~0.3–0.5 cm → **~0.5–0.75 dB**
nominal path loss. (Sanity: waveguide loss is a small slice of the link
budget vs. the 3 dB coupler — this asymmetry matters for F1 detectability
and should be stated explicitly in assumptions.md.)
**Suggested good-die spread:** normal, σ ≈ 25% of α (scaled from the
0.12/0.45 relative spread in [Ref 8]), split between wafer-level (radial
component — sidewall/etch trends are spatially correlated) and die-level.
**F1 severity scenarios:** additional +0.5 / +1.5 / +3 dB path loss
(mild/moderate/severe) — scenario assumptions.

## 6. Cross-cutting variation justifications

- **Si thickness uniformity (wafer-level):** 3σ = 1.65 nm (0.75%) across a
  300 mm SOI wafer [Ref 8] — justifies a small correlated wafer-level
  component on all geometry-dependent parameters.
- **Within-wafer spectral variation:** WDM channel-position 3σ of 6.1 nm
  within-wafer [Ref 8] — justification for wafer-level spread of any
  wavelength-sensitive term (GC peak, MZM V0 via phase errors).
- **Run-level laser stability:** a calibrated bench/test laser is stable to
  ≪1% over a test run; model run-level power drift at σ ≈ 0.1 dB, and put
  the big variation where it belongs — per-touchdown coupling (see §3).
  (This is an instrument-spec-level assumption; state it as such.)
- **I_reference_min:** set relative to reference-path noise floor: with
  nominal P_source = 0 dBm (1 mW), T_coupler −3 dB, T_split,ref −10 dB
  (10% tap), R = 0.85 A/W → I_ref ≈ 43 µA nominal — orders of magnitude
  above nA-scale dark current. A validity threshold of I_ref − I_dark >
  **1 µA** (≈ −16 dB below nominal) is a reasonable starting definition;
  document and revisit after first Monte Carlo run.
- **Target overkill rate for threshold derivation:** 0.5% (per v4.1
  example); confirm as the week-1 declared value.

## 7. Suggested P_source and split ratio (model conveniences)

- P_source = 0 dBm (1 mW) at the fiber — typical test-bench level.
- Splitter: 90/10 (monitor path / reference) — keeps the reference cheap in
  power terms while far above noise; a scenario knob, not a literature
  claim.

## References

1. imec, "−1 V bias 67 GHz bandwidth Si-contacted germanium waveguide p-i-n
   photodetector…", Opt. Express 24(5), 2016 — 0.93 A/W @1310 nm, dark
   current ≤4 nA @−1 V.
   https://opg.optica.org/oe/fulltext.cfm?uri=oe-24-5-4622
2. "High Performance p-i-n Photodetectors on Ge-on-Insulator Platform" —
   0.9 A/W @1310 nm, 2.5 nA @−1 V.
   https://pmc.ncbi.nlm.nih.gov/articles/PMC8145456/
3. "Performance of Ge/Si receivers at 1310 nm", Physica E / ScienceDirect —
   0.6 A/W NI-PD, ~200 nA @2 V, dark current 2 orders above III-V.
   https://www.sciencedirect.com/science/article/abs/pii/S138694770800307X
4. "Low Temperature Characteristics of Ge-on-Si Waveguide Photodetectors" —
   dark current 4.62 nA (300 K) → 94 pA (200 K); strong T dependence.
   https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12113715/
5. "Highly-efficient fiber to Si-waveguide free-form coupler…" (arXiv) —
   foundry-typical GC ≈ −3 dB, ~30 nm 1-dB BW; edge couplers ~1.5 dB with
   lensed fiber.
   https://arxiv.org/pdf/2312.13329
6. "Highly efficient perfectly vertical grating couplers… O-band"
   (Optics Communications, 2025) — −0.54 dB TE design; O-band SOTA context.
   https://www.sciencedirect.com/science/article/abs/pii/S0030401825010338
7. "Polarization combining 2D grating couplers on a-Si:H, photonic BiCMOS" —
   −5 dB CE with **±1.2 dB wafer variation** (C-band).
   https://www.researchgate.net/figure/Measured-propagation-losses-of-the-waveguides-with-the-220-nm-thick-Si-cores-The-error_fig2_261068594
8. "Highly uniform and low-loss passive silicon photonics devices using a
   300 mm CMOS platform" — 0.45±0.12 dB/cm wires; Si thickness 3σ 1.65 nm
   (0.75%); WDM channel 3σ 6.1 nm within-wafer.
   https://www.academia.edu/54899883/
9. "100 Gb/s Silicon Photonic WDM Transmitter with Misalignment-Tolerant
   Surface-Normal Optical Interfaces" — 0.7 dB excess loss within ±2 µm
   (measured); conventional GC ~±2–2.5 µm 1-dB tolerance context.
   https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6562409/
10. "High-speed, low-loss silicon Mach–Zehnder modulators with doping
    optimization", Opt. Express 21(4), 2013 — VπL < 2 V·cm; 1.9 dB on-chip
    IL; 7.5 dB ER @50 Gb/s with 6.5 dB IL.
    https://opg.optica.org/oe/fulltext.cfm?uri=oe-21-4-4116
11. "High Speed Silicon Carrier-Depletion MZM with 1.4 V·cm VπL" — 1.4 V·cm;
    6 dB ER; 2.5 dB excess loss.
    https://www.researchgate.net/publication/263827122
12. "Low-voltage, high extinction ratio carrier-depletion MZ silicon optical
    modulator" — 7.67 / 12.79 dB ER at 1–2 Vpp swings, 12.5 Gb/s.
    https://www.researchgate.net/publication/254036085
13. "Silicon MZM of extinction ratio beyond 10 dB at 10.0–12.5 Gbps" —
    8.1 dB ER, 6 dB loss (PIPIN, 1.8 mm).
    https://www.researchgate.net/publication/221774286
14. "Nanophotonic devices on thin buried oxide SOI" (arXiv) — strip
    waveguide propagation loss historically 1–5 dB/cm; <1 dB/cm with
    oxidation smoothing.
    https://arxiv.org/pdf/0912.0775
15. "Silicon Waveguides and Resonators with Sub-0.1 dB/cm Propagation Loss
    in a Foundry Process" (FiO 2021) — 0.064–0.075 dB/cm wide waveguides.
    https://opg.optica.org/abstract.cfm?URI=FiO-2021-FTh6B.4

---

## Hand-off instructions for the Claude Code session

1. Save this file as `notes/parameter-research.md` (it is research notes,
   not the deliverable).
2. Draft `docs/assumptions.md` using PLAN v4.1's Week 1 spec: MZM transfer
   function (§4 above, one documented sign convention), the five fault
   definitions with the literature-grounded/scenario split as tabulated
   here, the three-level variation model with the decomposition in §3/§6,
   spatial-model parameters (radial gradient on α and coupler loss),
   I_reference_min = 1 µA (marked "revisit after first MC run"), target
   overkill = 0.5%.
3. Every number in assumptions.md carries either a citation (from the
   reference list above) or an explicit "(scenario assumption)" tag —
   nothing unlabeled.
4. Sanity-check the nominal link budget end-to-end in dB in the document:
   0 dBm source → −3 dB GC → −0.5 dB split (90%) → −4 dB MZM peak →
   −0.75 dB waveguide → P at monitor PD ≈ −8.25 dBm ≈ 150 µW →
   I_monitor ≈ 127 µA. Confirm all downstream numbers are consistent with
   this scale.
5. Commit and push; update Status Log (Week 1 in progress/complete).
