# Simulation-Based Evaluation of a Wafer-Level Optical Test Method for Silicon-Photonic Dies

*Final report — July 2026. Simulations, figures, and named findings in this
repository: `sim/` (six notebooks, fixed seeds), `sim/figures/`,
`notes/findings.md`. Model parameters and their sourcing:
`docs/assumptions.md`. Motivation in depth: `docs/problem-statement.md`.*

---

## 1. What this is (and is not)

This is a **production test engineering case study** that uses silicon
photonics as its application domain. It builds a behavioral Monte Carlo
model of a simplified silicon-photonic optical path, wraps a virtual
wafer-sort test program around it, and evaluates — statistically, on
held-out populations — how much fault coverage an on-chip optical monitor
architecture achieves at a fixed good-die overkill rate, and how much a
reference-normalization branch improves it.

**The central question, in measurable form:**

> Under explicitly defined process variation and measurement uncertainty,
> what fault coverage can an on-chip optical monitor architecture achieve
> at a specified good-die overkill rate — and how much does reference
> normalization improve it?

**Honesty rules in force throughout** (they shaped what was built, not just
what was written):

- This is a *simulation-based evaluation of a conceptual methodology* — not
  a production-ready test program, and no fabricable transceiver was
  designed.
- Every escape, overkill, and coverage number is computed on **held-out
  Monte Carlo populations** that were never used to set test limits; limits
  come from **good-die calibration populations only**, never tuned on fault
  populations.
- Fault severities are **simulation scenarios**, not measurements of any
  commercial process. Findings are conditional on the assumed
  distributions; §10 states which conclusions lean on them hardest.
- The simulation never reports a diagnosis its measurements cannot
  physically support (§7.3), and no coverage is claimed for anything
  unmodeled (the continuity check appears in the flow for realism with
  zero claimed coverage).

## 2. The manufacturing problem, briefly

(Condensed from `docs/problem-statement.md`, which carries the full
argument and references.)

A silicon-photonic transceiver today cannot be fully tested until after
laser attach and fiber alignment — commonly the most expensive steps in the
product. Every die that fails at that first complete optical screen has
already consumed them. The goal state, standard in electrical IC
manufacturing for decades, is known-good-die screening at wafer sort; for
photonics it is blocked by two structural obstacles: coupling light at
wafer level requires per-die sub-micron optical alignment, and silicon does
not emit light, so the optical path has no stimulus until a laser exists.

Testing through the package and PCB instead is increasingly untenable at
200G-per-lane rates: fixture loss, uncorrectable discontinuities, and
crosstalk force a choice between test escapes and yield loss. An on-chip
monitor path — millimeters of waveguide instead of inches of PCB — is the
signal-integrity answer, and co-packaged optics turns wafer-level
known-good-die from desirable into effectively mandatory: nobody wants to
bond an unscreened photonic chiplet next to a multi-thousand-dollar switch
ASIC.

This study takes the monitor-path architecture as given and asks the test
engineer's question about it: *what does it actually catch, at what
overkill, and what should its limits be?* The stimulus is assumed external
(a calibrated laser through a grating coupler); the on-chip-source question
is deliberately quarantined in **Appendix A**
(`report/appendix-light-sources.md`) — it is the question any reviewer asks
("why not put the test source on-chip?"), and the methodology here is
source-agnostic by design.

## 3. Device model and test architecture

One lane, O-band (1310 nm), fixed-wavelength external calibrated laser. The
modulator is a Mach–Zehnder (MZM)-inspired behavioral model — a
fixed-wavelength source plus a voltage bias sweep is the natural MZM test.

```
External laser
      ↓
Input coupler
      ↓
Optical splitter
      ├── Reference photodetector            (I_reference)
      │
      └── MZM modulator → test waveguide → Monitor photodetector   (I_monitor)
```

**Measurement model** (all T_x are linear power-transmission ratios;
dimensional discipline is enforced in code — optical power in watts,
photocurrent in amperes, dB only through helper functions):

```
P_monitor_PD   = P_source · T_coupler · T_split,monitor   · T_modulator(V) · T_waveguide
P_reference_PD = P_source · T_coupler · T_split,reference · T_reference_path

I_monitor   = R_monitor_PD   · P_monitor_PD   + I_dark,monitor   + I_noise,monitor
I_reference = R_reference_PD · P_reference_PD + I_dark,reference + I_noise,reference
```

P_source and T_coupler are **common-mode** — they appear in both branches.
That is the entire physical basis of the experiment: whatever varies
common-mode can be cancelled by a ratio; whatever is per-branch (splitter
asymmetry, waveguide loss, each PD's responsivity and dark current) cannot.

**The two architectures under comparison:**

- **Architecture A (unnormalized):** pass/fail decisions from `I_monitor`.
- **Architecture B (reference-normalized):**
  `M_norm = (I_monitor − I_dark,monitor) / (I_reference − I_dark,reference)`.

**Normalization validity guard (mandatory program logic):** M_norm is
computed only when `I_reference − I_dark,reference > I_reference_min`
(1 µA, ≈ −16 dB below nominal, 50× the additive noise σ); otherwise the die
is binned *"reference path / measurement invalid"* — a division by a noisy
near-zero denominator is never allowed to masquerade as a measurement. The
dark-current test measures **both** photodetectors because both dark
currents enter M_norm.

The MZM transfer function
`T_modulator(V) = T_IL·(1 + m·cos(π(V−V0)/Vπ))/2` uses one documented
convention everywhere (V0 = peak-transmission bias; null at V0 ± Vπ).
Nominal end-to-end numbers pass a dB link-budget sanity check: 0 dBm source
→ −8.25 dBm ≈ 150 µW at the monitor PD → ≈127 µA of photocurrent against
10 nA dark current, reference branch ≈41 µA
(`sim/bist_model.py::verify_nominal`, demonstrated in
`sim/nominal_model_demo.ipynb`). Parameter values are literature-grounded
where possible (responsivity 0.85 A/W, dark 10 nA, coupler −3 dB, waveguide
1.5 dB/cm, Vπ 8 V) and explicitly tagged "(scenario assumption)" where not
— every number in `docs/assumptions.md` carries one tag or the other.

## 4. Fault model — exactly five, MZM-consistent

| # | Fault | Model action | Severities (mild/moderate/severe) | Detected by |
|---|-------|--------------|----------------------------------|-------------|
| F1 | Increased waveguide loss | added monitor-path loss | +0.5 / +1.5 / +3 dB | monitor-power test |
| F2 | Extinction-ratio degradation | reduce modulation depth m | static ER → 15 / 10 / 6 dB | bias sweep (ER) |
| F3 | Bias-point shift | displace V0, random sign | 0.4 / 0.8 / 2.0 V (5/10/25% of Vπ) | bias sweep (V0 estimate) |
| F4 | Reduced monitor responsivity | scale R | −10% / −20% / −50% | monitor-power test |
| F5 | Elevated dark current | scale monitor I_dark | ×5 / ×20 / ×100 | dark test (both PDs) |

All severity values are **scenario assumptions**. F1 and F4 are physically
confounded by construction — `I ∝ T_waveguide · R_PD` — and §7.3 treats
that honestly rather than hiding it.

## 5. Variation model — hierarchical, because wafers are not IID dies

A calibrated external laser does not vary per die; what looks like per-die
variation is mostly per-touchdown coupling plus slower drift. The model
therefore has three levels (`docs/assumptions.md` §7 for every σ and its
justification):

- **Run-level:** laser drift (σ 0.1 dB), instrument gain error (0.5%),
  chuck temperature offset (1 K; drives dark current via a coefficient
  anchored to published Ge-PD data).
- **Wafer-level:** process-center shifts in coupling (σ 0.3 dB), waveguide
  loss (10%), responsivity (1.5%), MZM bias point (0.24 V).
- **Die-level:** per-touchdown coupling (σ 0.25 dB), responsivity (5%),
  waveguide loss (15%), lognormal dark current, bias point (0.16 V), static
  ER (1 dB), splitter asymmetry (0.1 dB, deliberately NOT common-mode), and
  20 nA additive measurement noise per reading.
- **Spatial terms** (deterministic, radial): coupling +0.3 dB and waveguide
  loss +15% at the wafer edge — minimal by design, existing so wafer maps
  mean something.

This hierarchy turned out to be the single most consequential modeling
choice in the study: three of the fourteen named findings are the same
lesson — *group count, not die count, governs tail statistics* — surfacing
in three different places (§7.4, §7.6, §7.7).

## 6. Methodology — the statistical discipline

- **Calibration population** (5 000 good dies): the only data test limits
  ever see. Every metric's limit is an empirical quantile at the **same
  declared 0.5% per-metric target overkill**; each architecture derives its
  own power-test limit on its own metric (never a shared threshold), and
  fault populations are never used to place limits (which would make
  results depend on assumed severities).
- **Held-out evaluation populations** (different seeds, by construction —
  population generators require an explicit seed argument): the only data
  reported numbers come from.
- **Diagnostic fault populations** (per fault × severity): instruments for
  measuring coverage, not claims about any production mix.
- **Production-mix populations** (§7.8): explicitly assumed prevalences run
  as sensitivity scenarios only.

**The virtual test program**, in flow order: continuity check *(in the flow
for realism; not simulated; zero claimed coverage)* → dark-current test,
both PDs → reference measurement + validity check → monitor-power test
(the architecture-specific metric) → MZM bias sweep, from which two
metrics derive: static extinction ratio, and the bias point V0 estimated by
projecting the sweep onto its fundamental (offset- and gain-immune, and
finer than the 0.5 V sweep grid — a peak-picking estimator cannot resolve
the mild F3 shift at all). A failing die is binned by its **first failing
test**; F1 and F4 land in one composite bin, *"optical path / detector
degradation."*

**Test time** is parameterized only:
`t_die = t_contact + t_settle + n_bias·t_point + t_processing` with
n_bias = 33 in the modeled sweep. No throughput numbers are claimed.

## 7. Results

All numbers below are from held-out populations, with the generating
notebook cited. Severity levels are scenario assumptions throughout.

### 7.1 Headline: reference normalization, compared fairly

The vertical slice (`sim/vertical_slice.ipynb`) compares the architectures
at equal 0.5% *target* overkill: B's good-die spread is tighter (8.6% vs
11.2% relative), and held-out F1-moderate coverage jumps from 67.0% to
92.4% while F4-moderate moves only 42.1% → 51.8%.

![A-vs-B comparison](../sim/figures/ab_comparison_vertical_slice.png)

The guardband study (`sim/guardband_sensitivity.ipynb`) then makes the
comparison fair at every operating point by sweeping the limit and plotting
escape against **achieved** overkill:

![Escape vs overkill](../sim/figures/escape_vs_overkill.png)

**Architecture B dominates A for both faults at every operating point.**
At ~0.5% achieved overkill, F1-moderate escapes fall **46% → 7%** and
F4-moderate escapes fall **76% → 39%**. The single-threshold view had
understated B's value for F4, because the two architectures' individual
thresholds landed at different achieved overkill — trade-off curves, not
point comparisons, are the fair instrument (finding F-10). Mechanism, in
both cases: normalization cancels the common-mode coupling/laser variation;
for F1 the fault competes directly with that cancelled variation, for F4
the benefit is indirect (a tighter good-die distribution lets the same
overkill budget reach deeper into the fault population — responsivity
variation itself is per-branch and is *not* cancelled).

### 7.2 Second headline: normalization stabilizes limit-*setting*, not just screening

Thirty replicate calibrations at each of several sizes, each deriving its
own 0.5%-target limits, evaluated against one fixed 20 000-die held-out
population (`sim/guardband_sensitivity.ipynb`):

![Calibration-size sensitivity](../sim/figures/calibration_size_sensitivity.png)

Architecture A's achieved overkill spans **0.06–1.61%** (10–90% band) when
limits come from 5 calibration wafers, and still 0.27–0.80% at 50 wafers.
**Architecture B's band is far narrower at every size** (0.30–0.95% at 5
wafers): M_norm removes the wafer-level coupling shifts that dominate A's
tail-quantile noise, so the reference branch pays off twice — the limit is
easier to *set*, and the metric is better to *screen with* (finding F-9).
This is a distinct, less obvious argument for the reference branch than the
screening result.

### 7.3 Honest negative result: F1 and F4 are detectable but not diagnosable

A single monitor-power measurement sees only the product
`T_waveguide · R_PD`. Reference normalization removes source and coupling
variation from that measurement — it does **not** separate waveguide loss
from responsivity loss. Nothing in this architecture does. Failing dies go
to the composite bin *"optical path / detector degradation"*; per-fault
coverage is reportable in this study only because the simulation knows
which fault it injected. The test program cannot know, and the report never
pretends otherwise. Diagnosis would require an additional measurement path
(a waveguide bypass, or an independent detector stimulus) — future work by
definition (finding F-2).

This is the study's clearest example of its secondary question: *which
fault classes are fundamentally confounded by the available measurements?*
"Detectable but not diagnosable" is a valid and valuable answer.

### 7.4 The guardband finding: group count governs quantile precision

The vertical slice's first run already showed it: at a 0.5% target, the
held-out overkill came in at 0.76% (A) / 0.68% (B) — not because anything
was mis-derived, but because a 5 000-die calibration population contains
only 25 wafers and 5 runs, and wafer/run-level correlation makes the
effective sample size at the 0.5% tail closer to the *group* count than the
die count (finding F-3). The replicate study of §7.2 quantifies it, and the
same effect reappears on the evaluation side: fault populations spanning ~3
wafers carry visible "wafer luck" in their coverage estimates (finding
F-8), and single unlucky wafers can dump most of themselves through a
two-sided window at once (§7.8, finding F-13).

**Production translation:** size calibration sets in wafers and runs, not
dies; place limits with an explicit margin for quantile uncertainty; treat
sub-0.5% overkill targets with suspicion unless the calibration group count
supports them (the 0.1–0.2% settings in §7.1's sweep were simply not
realized — achieved overkill was quantile-noise-limited).

### 7.5 The excursion finding: the normalized metric and its denominator carry different information

A held-out wafer was simulated with a −1.0 dB coupling process excursion —
every die on it *good* (`sim/wafer_maps.ipynb`):

![Excursion wafer maps](../sim/figures/wafer_maps_excursion.png)

Architecture A fails 77% of the wafer. Every one of those kills is
overkill, but the wafer map makes the excursion unmissable. Architecture B
passes 97% — **its per-die decisions are correct, and precisely because
they are correct, the excursion vanishes from the pass/fail record.**
Normalization cancels common-mode signals; a process excursion *is* a
common-mode signal.

The resolution is already in the flow: the reference measurement itself.
Median I_reference on the excursion wafer drops by the full −1.5 dB (the
injected −1.0 dB plus that wafer's own draw). **Recommendation:** keep B's
normalized screening for die decisions *and* trend per-wafer/per-run
I_reference as an SPC signal (finding F-12). The ratio and its denominator
are different instruments; a test program should read both. Relatedly,
fixed limits tax edge dies under Architecture A (overkill 3.1% at center →
4.9% at edge, from the model's radial terms), which B flattens but does not
erase — the radial waveguide-loss term rides the monitor branch only
(finding F-11; `sim/figures/edge_overkill.png`,
`sim/figures/wafer_maps_good.png`).

### 7.6 Program-level overkill stacks — and why B briefly looked worse than A

With every metric's limit at a 0.5% per-metric target, the full program
rejects **3.32% (A) / 3.64% (B)** of held-out good dies
(`sim/full_coverage.ipynb`): five near-disjoint tails (dark ×2 → one test,
power, ER, bias) stack roughly additively, each further inflated by the
finite-calibration effect of §7.4 (per-test achieved overkill ran 0.5–1.1%
against the 0.5% target). A real program budgets *total* overkill and
allocates it across tests (finding F-6).

The suspicious detail — B's program total exceeding A's while B wins every
per-fault comparison — was investigated rather than hand-waved
(`sim/program_overkill_check.ipynb`). The dark, ER, and bias tests are
shared between architectures and cancel exactly in the A−B difference; the
reference-validity bin fired zero times on good dies; the entire difference
sits in the power-test limit, an empirical 0.5% quantile from one 25-wafer
calibration. Across 30 replicate calibrations against a fixed held-out
population, the expectation reverses: **program-level overkill mean 2.76%
(A) vs 2.14% (B)**, power-test component 1.01% [0.27–1.84] vs 0.37%
[0.25–0.52]. The single coverage-run calibration had drawn a loose A limit
and a slightly tight B one; the observed +0.32% (B−A) sits inside the
replicate band (−1.40% to +0.12%). Conclusion: a quantile-draw artifact —
and one more demonstration of §7.2's stability result.

### 7.7 Full coverage matrix, ROC, and the two instructive weak spots

The complete held-out matrix (5 faults × 3 severities × both
architectures) is in `sim/results/coverage_matrix.csv`; per-metric ROC
curves in:

![ROC per metric](../sim/figures/roc_per_metric.png)

The ROC panels are a blindness map: power metrics see F1/F4 (and partially
F2, whose reduced modulation depth also lowers peak transmission), ER sees
F2, bias-shift sees F3, dark sees F5 — and each metric sits on the diagonal
for the faults its physics cannot reach. Moderate-severity coverage (A/B):
F1 79.8/95.0, F2 100/100, F3 42.0/42.0, F4 45.0/53.0, F5 98.8/98.8.

Two weak spots are more instructive than the strong ones:

- **F3 at 42%:** the moderate bias shift (0.8 V) lands almost exactly at
  the two-sided window edge (±0.85 V), so roughly half of each
  displaced population crosses it. The window is that wide because
  *good-die* V0 varies (wafer σ 0.24 V + die σ 0.16 V) — the fault must
  outrun legitimate process variation, and at 10% of Vπ it barely does.
  The measurement itself is not the bottleneck: the fundamental-projection
  estimator resolves shifts far below the sweep grid; peak-picking would
  have made even severe F3 marginal (finding F-4). The bias-shift test is
  also architecture-independent — normalization cannot help a phase
  measurement — so this row is identical for A and B by construction.
- **F5-mild at 28%:** the dark test is noise-floor-limited. Good-die dark
  current (~10 nA) is read through 20 nA of additive instrument noise, so
  the dark limit (≈66 nA) is set by the instrument, not the device, and a
  ×5 fault sits inside it. A production program would average multiple dark
  readings — a test-time trade this model parameterizes but does not claim
  numbers for (finding F-5).

One attribution artifact worth naming: F2-*severe* dies mostly bin as
"optical path / detector degradation," not "modulator extinction," because
an ER of 6 dB also drops peak transmission ~1 dB and the power test fires
first in flow order. Detection is unaffected; Pareto charts built from bins
inherit the flow order (finding F-7).

### 7.8 Production-mix scenarios (prevalence-conditional by construction)

Three assumed mixes (98/90/75% good; faults equal across F1–F5, severities
50/35/15) run through the full program (`sim/production_mix.ipynb`,
`sim/figures/production_mix_bins.png`): apparent yield 95.8/89.2/83.3% (A)
vs 95.7/88.8/81.8% (B); outgoing defective fraction among shipped dies
0.9/4.4/13.2% (A) vs 0.8/4.0/11.9% (B). Two statements survive the
prevalence caveat: on a healthy process most of the fallout is overkill
(~72% of failed dies in the high-yield mix are good — overkill reduction
beats coverage improvement there), and outgoing quality rides on
mild-severity escapes, which every fault's ladder shows are the hard ones
(finding F-14). En route, the bias test produced whole-wafer kill events —
single good wafers losing up to 72% of their dies when a ~2σ wafer-level V0
draw met the fixed two-sided window (finding F-13): wafer-correlated
metrics need wafer-aware limits, or per-wafer referencing — the bias-test
analog of Architecture B.

## 8. Proposed correlation strategy (a proposal — no correlation data exists)

The monitor path is deliberately not the mission path: it measures the
modulator through a splitter and a test waveguide, not through the
customer's fiber. A wafer-level reading therefore earns production meaning
only through a built, maintained mapping:

1. **Wafer-level metrics** (this study's set: I_monitor or M_norm, static
   ER, bias-point shift, both dark currents — plus per-wafer I_reference
   trends per §7.5).
2. **Package-level characterization** of the same dies through the mission
   path, on a characterization sample.
3. **Per-metric correlation model** with confidence intervals — which
   wafer metrics predict which final-test failures (per-metric, because
   §7.7 shows the metrics carry disjoint fault information).
4. **Guardband derivation from the model's uncertainty** — explicitly
   trading escapes against overkill, with the §7.4 quantile-uncertainty
   margin included, not just measurement error.
5. **Deployed production limits plus a monitoring loop** that re-derives
   them as the process drifts, with reference-branch SPC (§7.5) as the
   excursion tripwire.

This study supplies the first link (metrics that respond measurably and
distinguishably to modeled faults) and the statistical machinery for the
fourth. Steps 2–3 require hardware and production data this project does
not have and does not simulate — the strategy is a proposal, and is labeled
as one everywhere it appears.

## 9. Test-flow summary (production-style)

```
Continuity check                     [not simulated; zero claimed coverage]
→ Dark-current test, BOTH PDs        [upper limits; F5]
→ Reference measurement              [validity: I_ref − I_dark > 1 µA,
                                      else bin "reference invalid";
                                      per-wafer I_reference SPC trend]
→ Monitor-power measurement          [Arch A: I_monitor | Arch B: M_norm;
                                      lower limit; F1/F4 composite bin]
→ MZM bias sweep (33 pts, 0–2Vπ)     [static ER lower limit (F2);
                                      |V0 shift| two-sided limits (F3)]
→ Apply limits (calibration-derived, per-architecture, equal target overkill)
→ Bin (first failing test) → record die + wafer/run context
```

Test time parameterized as `t_contact + t_settle + 33·t_point +
t_processing`; no throughput claims.

## 10. Limitations — which conclusions depend on the assumptions

- **The A-over-B *ordering* is robust; the *sizes* are not.** B's advantage
  exists because (and only to the extent that) source/coupling variation is
  common-mode and comparable to fault signatures. The assumed coupling
  decomposition (wafer σ 0.3 dB + touchdown σ 0.25 dB, literature-scaled
  but allocation flagged as a scenario choice in `docs/assumptions.md`
  §11) directly sets the 46%→7% and 76%→39% numbers. Halve the coupling
  variation and B's margin shrinks accordingly.
- **All coverage numbers are severity-conditional.** The mild/moderate/
  severe ladders are scenarios; the qualitative shape (mild severities
  escape everywhere) is the durable part.
- **The group-count findings (§7.2, §7.4, F-13) depend on the hierarchical
  variance allocation** — they exist because wafer/run terms exist. Their
  magnitude would change with the allocation; their existence would not,
  in any process with wafer-level correlation (i.e., every real process).
- **The dark-test result assumes 20 nA additive instrument noise** (a
  scenario value) — the F5-mild escape rate is an instrument statement,
  not a device statement.
- Behavioral MZM (no ring variant, no spectral dimension, single
  wavelength, quasi-static sweep only); no receiver chain; additive
  Gaussian noise only (no RIN, no 1/f); some cited parameter values are
  C-band where O-band data was thin (marked in `docs/assumptions.md`).
- No production data of any kind: the correlation strategy is unvalidated
  by construction, and nothing here claims production readiness.

## 11. Future work

From the plan's out-of-scope list, in rough order of value: an additional
measurement path to break the F1/F4 confound (bypass waveguide or
independent detector test); the ring-modulator variant and
tunable-wavelength sweeps (spectral signatures would add diagnosis power);
receiver-chain modeling toward a true loopback; multi-lane scaling;
validating the correlation strategy on real wafer↔final-test data; the
integrated test source itself (Appendix A surveys candidates and ends with
a decision rule, not a winner — and notes that any integrated source
arrives with its own variation, making the Architecture B machinery a
prerequisite for it, not an alternative).

---

*Appendix A: `report/appendix-light-sources.md` — feasibility survey of an
integrated optical test source.*
