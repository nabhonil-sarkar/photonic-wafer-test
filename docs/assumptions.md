# Model Assumptions and Week-1 Definitions

*Week 1 deliverable — photonic-bist project, PLAN v4.1.*
*v1.0 — 2026-07-15 (Week 1 baseline; committed in the repo's initial
commit). Numeric values sourced from `notes/parameter-research.md`;
reference numbers below match its list. Flagged items in §11 remain open —
notably I_reference_min, to be revisited after the first Monte Carlo run.*

**Sourcing discipline (PLAN v4.1):** every number in this document carries
either a citation **[Ref N]** (literature-grounded) or an explicit
**(scenario assumption)** tag. Nothing is unlabeled. Fault severities are
simulation scenarios, not claimed measurements of any commercial process.

**Wavelength caveat:** the model is O-band (1310 nm). Some cited values are
C-band (1550 nm) where O-band data was thinner; these are marked. For a
behavioral model this is acceptable — magnitudes are representative of
silicon-photonics platforms generally, with O-band values used where
available.

---

## 1. Global model constants

| Quantity | Value | Source |
|---|---|---|
| Wavelength | 1310 nm (O-band), fixed | PLAN v4.1 device model |
| Source power P_source | 0 dBm = 1 mW at fiber | (scenario assumption — typical test-bench level) |
| Splitter ratio | 90/10 (monitor / reference): T_split,monitor = −0.46 dB, T_split,reference = −10.0 dB | (scenario assumption — model convenience knob, not a literature claim) |
| Monitor-path waveguide length L_mon | 0.5 cm | (scenario assumption) |
| Reference-path transmission T_reference_path | −0.2 dB | (scenario assumption — short reference waveguide, ~0.1 cm at nominal α plus margin) |
| Test bias for PD measurements | ~−1 V reverse bias | context for [Refs 1, 2] dark/responsivity values |

## 2. Measurement model (from PLAN v4.1 — restated for completeness)

All T_x are linear power-transmission ratios (0–1); dB↔linear conversion
only through helper functions in the code.

```
P_monitor_PD   = P_source · T_coupler · T_split,monitor   · T_modulator(V) · T_waveguide
P_reference_PD = P_source · T_coupler · T_split,reference · T_reference_path

I_monitor   = R_monitor_PD   · P_monitor_PD   + I_dark,monitor   + I_noise,monitor
I_reference = R_reference_PD · P_reference_PD + I_dark,reference + I_noise,reference
```

Common-mode factors (P_source, T_coupler) are what Architecture B's
normalization can cancel. T_split asymmetry, T_reference_path,
per-branch PD parameters, and per-branch noise are NOT common-mode and
bound how much normalization can help.

Architecture A metric: `I_monitor`.
Architecture B metric: `M_norm = (I_monitor − I_dark,monitor) / (I_reference − I_dark,reference)`,
subject to the validity check in §9.

## 3. MZM transfer function (behavioral, imbalanced-MZI form)

```
T_modulator(V) = T_IL · (1 + m·cos(π·(V − V0)/Vπ)) / 2
```

**Documented sign convention (one convention everywhere):**
- **V0 is the peak-transmission bias.** T_modulator(V0) = T_IL (maximum).
- Transmission null at V = V0 ± Vπ; quadrature points at V = V0 ± Vπ/2.
- F3 displaces V0; F2 reduces m.

*Drafting note:* `notes/parameter-research.md` §4 proposed a `+π` phase
offset described as placing V = V0 at maximum transmission; with `+π` the
cosine equals −1 at V = V0, which is the null. The form above (no offset)
implements the stated intent — V0 = maximum — and is the single convention
used in all code and documents.

| Parameter | Nominal | Source |
|---|---|---|
| Vπ | 8 V | [Refs 10, 11, 12]: VπL ≈ 1.4–2.6 V·cm depletion-mode; ~1.6 V·cm at a 2 mm phase shifter → 8 V |
| T_IL (peak transmission) | −4.0 dB | [Ref 10]: on-chip insertion loss 1.9–6.5 dB across designs; −4 dB mid-range |
| Static extinction ratio | 20 dB → m = 0.980 | (scenario assumption — quasi-static bias-sweep ER is arm-imbalance-limited and substantially higher than the dynamic 6–13 dB cited at speed [Refs 10, 12, 13]) |
| V0 nominal | 4.0 V | (scenario assumption — model convenience; places peak and null inside the sweep window) |
| Bias sweep window | 0–16 V (2·Vπ), covers peak (4 V) and null (12 V) | (scenario assumption; point count and timing defined with the test-time model, weeks 2–3) |

Static ER ↔ m mapping: `ER_linear = (1+m)/(1−m)`; m = 0.980 → 99 ≈ 20 dB.

## 4. Nominal literature-grounded parameters

| Parameter | Nominal | Source |
|---|---|---|
| PD responsivity R (both PDs) | 0.85 A/W at 1310 nm | [Refs 1, 2, 3]: 0.93 A/W best-in-class waveguide Ge p-i-n; 0.9 A/W GOI; 0.6 A/W uncoated normal-incidence |
| PD dark current I_dark (both PDs) | 10 nA at test bias | [Refs 1, 2, 3]: best-in-class 2.5–4 nA at −1 V; older devices ~200 nA; 10 nA = representative good production device |
| Input coupling T_coupler | −3.0 dB (grating coupler, ~30 nm 1-dB BW) | [Ref 5]: foundry-typical GC (SOTA sub-1 dB exists [Refs 5, 6] but wafer test uses standard PDK couplers) |
| Waveguide propagation loss α | 1.5 dB/cm (220 nm SOI strip) | [Refs 8, 14]: 0.45 ± 0.12 dB/cm on a modern 300 mm platform; historical 1–5 dB/cm; 1.5 dB/cm = conservative standard-platform O-band value |
| Monitor-path waveguide loss | −0.75 dB (α · L_mon = 1.5 × 0.5) | derived; L_mon is a (scenario assumption) |

The reference PD uses the same R and I_dark distributions as the monitor PD
(both dark currents appear in M_norm; the dark-current test measures both).

## 5. Nominal link-budget sanity check (dB, end-to-end)

Monitor path:

| Stage | dB | Running level |
|---|---|---|
| Source | — | 0.00 dBm |
| Input coupler | −3.00 | −3.00 dBm |
| Splitter (90%) | −0.46 | −3.46 dBm |
| MZM at formula peak T_IL·(1+m)/2 | −4.04 | −7.50 dBm |
| Test waveguide | −0.75 | −8.25 dBm |

P_monitor_PD ≈ −8.25 dBm ≈ **149.6 µW** → I_photo = 0.85 × 149.6 µW ≈
**127.1 µA**, vs. I_dark = 10 nA (photocurrent ≈ 4 orders above dark).
*(Corrected 2026-07-16 after the weeks-2–3 build: the §3 transfer function's
maximum is T_IL·(1+m)/2 = 0.99·T_IL = −4.04 dB, not T_IL itself; budget is
now formula-exact and matches the hand-off estimate of ~127 µA. Verified in
code by `sim/bist_model.py::verify_nominal()`.)*

Reference path: 0 dBm − 3.0 (coupler) − 10.0 (10% tap) − 0.2 (ref path)
= −13.2 dBm ≈ 47.9 µW → **I_reference ≈ 41 µA** — three orders of magnitude
above nA-scale dark current. Nominal M_norm ≈ 127/41 ≈ 3.1 (dimensionless).

MZM null on the monitor path: 20 dB below peak → ≈1.5 µW → ≈1.3 µA, still
~60× the additive noise σ (§7), so the 20 dB static ER is measurable within
the model's dynamic range (instrument floor ≈ 127 µA / 20 nA ≈ 38 dB).

**Stated asymmetry relevant to F1:** nominal waveguide loss (−0.75 dB) is a
small slice of the budget next to the −3 dB coupler, and good-die coupling
variation (σ = 0.3 dB wafer shift plus up to +0.3 dB radial, + 0.25 dB per
touchdown, §7–§8) is comparable to a mild F1 shift (+0.5 dB). Mild-F1 detectability therefore hinges on Architecture
B's cancellation of coupling variation — this is the asymmetry that makes
the A/B experiment meaningful, and it is stated here up front.

## 6. Fault definitions (exactly five — MZM-consistent)

Severity levels are **(scenario assumptions)** throughout — applied in the
full build; the vertical slice uses one severity (moderate) and F1/F4 only.

| # | Fault | Model action | Severities (mild / moderate / severe) | Literature anchor |
|---|---|---|---|---|
| F1 | Increased waveguide loss | Add loss to monitor-path T_waveguide | +0.5 / +1.5 / +3 dB | severity = scenario; nominal α from [Refs 8, 14] |
| F2 | Extinction-ratio degradation | Reduce m | static ER → 15 / 10 / 6 dB (m = 0.939 / 0.818 / 0.599) | severity = scenario; dynamic-ER context 6–13 dB [Refs 10, 12, 13] |
| F3 | Bias-point shift (MZM operating point) | Shift V0 | ±5% / ±10% / ±25% of Vπ = 0.4 / 0.8 / 2.0 V | severity = scenario |
| F4 | Reduced PD responsivity | Scale monitor R | −10% / −20% / −50% | severity = scenario; nominal R from [Refs 1–3] |
| F5 | Increased dark current | Scale monitor I_dark | ×5 / ×20 / ×100 | severity = scenario; consistent with the ~3-decade literature span [Refs 1–3] |

**F1/F4 confound (restated per PLAN):** `I ∝ T_waveguide · R_PD`; a single
monitor-power measurement cannot separate them, and reference normalization
does not either. Failing bin: **"optical path / detector degradation."**
No component-level diagnosis is claimed anywhere.

## 7. Hierarchical variation model (three levels)

The calibrated external laser does not vary independently per die; apparent
per-die variation is dominated by per-touchdown coupling plus slower drift.
Distributions below are good-die (fault-free) variation.

**Run-level (shared by all dies in a test run):**

| Term | Distribution | Justification |
|---|---|---|
| Laser power drift | Normal in dB, σ = 0.1 dB | instrument-spec-level assumption: calibrated bench laser stable to ≪1% over a run (stated as such) |
| Instrument gain error | Normal, σ = 0.5% multiplicative on current readings | (scenario assumption) |
| Chuck temperature offset ΔT | Normal, σ = 1 K | (scenario assumption); acts on dark current as exp(κ·ΔT), κ ≈ 0.039 K⁻¹ anchored to the 300 K→200 K dark-current ratio in [Ref 4] |

**Wafer-level (shared by all dies on a wafer):**

| Term | Distribution | Justification |
|---|---|---|
| Coupling-loss process shift | Normal in dB, σ = 0.3 dB | scaled from the ±1.2 dB across-wafer GC variation datapoint [Ref 7] (C-band) |
| Waveguide α process shift | Normal, σ = 10% of nominal α | part of the 0.12/0.45 relative spread in [Ref 8], allocated across wafer + die levels (allocation = scenario assumption) |
| Responsivity process shift | Normal, σ = 1.5% | "small correlated component" justified by 300 mm Si-thickness uniformity, 3σ = 0.75% [Ref 8]; exact value = scenario assumption |
| MZM V0 process shift | Normal, σ = 3% of Vπ (0.24 V) | (scenario assumption); wafer-level spread of phase-sensitive terms justified by within-wafer WDM-channel 3σ = 6.1 nm [Ref 8] |
| Radial gradient | deterministic, §8 | — |

**Die-level (independent per die/touchdown):**

| Term | Distribution | Justification |
|---|---|---|
| Coupling per touchdown | Normal in dB, σ = 0.25 dB | GC 1-dB misalignment tolerance ±2–2.5 µm and 0.7 dB within ±2 µm measured [Ref 9]; sub-µm prober repeatability → a few tenths of a dB |
| Responsivity | Normal, σ = 5% | single-digit-% spread defensible given sub-1% 3σ thickness uniformity [Ref 8]; exact value = scenario assumption |
| Waveguide α | Normal, σ = 15% of nominal | remainder of the [Ref 8] relative spread (allocation = scenario assumption) |
| Dark current | Lognormal, σ_ln = 0.5 (±1σ ≈ 6–16 nA around 10 nA) | lognormal because dark current is multiplicative-defect driven, strictly positive, spans decades in literature [Refs 1–3]; σ value = scenario assumption |
| MZM V0 | Normal, σ = 2% of Vπ (0.16 V) | (scenario assumption) |
| Static ER | Normal in dB, σ = 1 dB around 20 dB, mapped to m | (scenario assumption) |
| Splitter asymmetry | Normal in dB, σ = 0.1 dB per branch | (scenario assumption); explicitly NOT common-mode — bounds Architecture B's achievable cancellation |
| Measurement noise I_noise | Additive Gaussian per reading, σ = 20 nA | (scenario assumption — instrument floor; SNR ≈ 6400 at nominal monitor current) |

Coupling decomposition matters most: the wafer + touchdown structure is
exactly the variation Architecture B should cancel, and its two-level
structure is what makes the A/B comparison non-trivial
(`notes/parameter-research.md` §3).

## 8. Spatial model parameters

Per PLAN: `x_i = μ + Δ_wafer + Δ_radial(r_i) + ε_i`, with r_i the die's
normalized radial position (0 = center, 1 = edge). Radial terms are
deliberately minimal and exist so wafer maps mean something (edge-region
overkill under a fixed limit; visibility of a process excursion).

| Parameter with radial term | Δ_radial(r) | Edge value | Tag |
|---|---|---|---|
| Coupling loss (dB) | +0.3 · r² dB | +0.3 dB at edge | (scenario assumption; magnitude consistent with the ±1.2 dB wafer range [Ref 7]) |
| Waveguide α | +15% · r² of nominal | +0.225 dB/cm at edge | (scenario assumption; sidewall/etch trends are spatially correlated — direction from [Ref 8] platform data, magnitude scenario) |

All other parameters carry no radial term (their Δ_wafer shift only).
Regional-yield statements in the report are permitted only because these
two terms exist.

## 9. Normalization validity: I_reference_min

M_norm is computed **only when**
`I_reference − I_dark,reference > I_reference_min`; otherwise the die is
assigned the **"reference path / measurement invalid"** bin — never divide
by a noisy near-zero denominator.

**Declared value: I_reference_min = 1 µA** — **revisit after the first
Monte Carlo run.** Rationale: nominal I_reference ≈ 41 µA (§5), so 1 µA is
≈ −16 dB below nominal — far below any good-die excursion the §7
distributions can produce — while being 50× the additive noise σ (20 nA)
and ~100× nominal dark current, so a reading below it indicates a genuinely
broken reference path rather than noise.

The dark-current test measures **both** photodetectors (laser off); both
dark currents are required inputs to M_norm.

## 10. Threshold-derivation policy (declared week-1 values)

- **Target good-die overkill rate: 0.5%** per architecture (PLAN v4.1
  example value, hereby confirmed as the declared week-1 value).
- Each architecture derives its own limit independently from the good-die
  calibration population at that equal target overkill; thresholds are
  never shared across architectures and never tuned on fault populations.
- All reported overkill/escape/coverage numbers come from held-out
  evaluation populations generated with different seeds.

## 11. Flagged decisions and open items

1. **Transfer-function convention** fixed as §3 (V0 = peak transmission);
   deviation from the notes' `+π` form documented there.
2. **I_reference_min = 1 µA** is provisional — revisit after first MC run.
3. **Variance allocation** across wafer/die levels for α and coupling is a
   scenario choice constrained by totals from [Refs 7, 8]; sensitivity of
   A/B results to this allocation belongs in the weeks-6–7 sensitivity
   analysis.
4. C-band-sourced values ([Ref 7]; parts of [Ref 8]) used where O-band data
   was thinner — marked above.
5. Bias-sweep point count and test-time parameters (t_contact, t_settle,
   t_point, t_processing) are deferred to the nominal-model phase
   (weeks 2–3); they do not affect week-1 statistical definitions.

## References

Numbering matches `notes/parameter-research.md`, which carries full titles
and URLs.

1. imec, Opt. Express 24(5), 2016 — Ge waveguide p-i-n: 0.93 A/W @1310 nm,
   dark ≤4 nA @−1 V.
2. Ge-on-insulator p-i-n PDs — 0.9 A/W @1310 nm, 2.5 nA @−1 V.
3. Ge/Si receivers at 1310 nm — 0.6 A/W normal-incidence, ~200 nA @2 V.
4. Low-temperature Ge-on-Si waveguide PDs — 4.62 nA (300 K) → 94 pA
   (200 K).
5. Free-form fiber-to-Si coupler (arXiv 2312.13329) — foundry-typical GC
   ≈ −3 dB, ~30 nm 1-dB BW.
6. Perfectly vertical O-band grating couplers (Opt. Commun. 2025) —
   −0.54 dB TE design.
7. 2D grating couplers, photonic BiCMOS — ±1.2 dB across-wafer variation
   (C-band).
8. 300 mm CMOS-platform passive silicon photonics — 0.45±0.12 dB/cm;
   Si thickness 3σ 0.75%; WDM channel 3σ 6.1 nm within-wafer.
9. Misalignment-tolerant surface-normal optical interfaces — 0.7 dB excess
   within ±2 µm.
10. Doping-optimized silicon MZMs, Opt. Express 21(4), 2013 — VπL < 2 V·cm;
    1.9 dB IL; ER/IL trade.
11. Carrier-depletion MZM, VπL = 1.4 V·cm — 6 dB ER, 2.5 dB excess loss.
12. Low-voltage high-ER carrier-depletion MZM — 7.67/12.79 dB ER at 1–2 Vpp.
13. Silicon MZM, ER > 10 dB at 10–12.5 Gbps — 8.1 dB ER, 6 dB loss.
14. Thin-BOX SOI nanophotonics (arXiv 0912.0775) — strip loss historically
    1–5 dB/cm.
15. Sub-0.1 dB/cm foundry silicon waveguides (FiO 2021) — 0.064–0.075 dB/cm
    (wide waveguides; not representative of the monitor path).
