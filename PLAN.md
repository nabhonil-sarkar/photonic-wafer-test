# Simulation-Based Evaluation of a Wafer-Level Optical Test Method for Silicon-Photonic Dies

> **Purpose of this file:** Persistent context for Claude Code sessions and my own tracking.
> Claude: read this entire file at the start of every session before doing anything.
> Update the Status Log at the bottom at the end of every session.
>
> **PLAN v4.1 — EXECUTION BASELINE (July 2026). THE PLAN IS FROZEN.**
> Do not revise this plan further unless implementation exposes a genuine
> modelling problem; log any such problem in the Status Log and raise it
> before changing scope. History: v1 layout+trade-study project → v2 rescope
> to simulation-based statistical test methodology → v3 Appendix A spec →
> v4 technical-review pass (corrected measurement model, MZM, A/B reference
> experiment, held-out populations, hierarchical variation, spatial model,
> vertical-slice milestone) → **v4.1 final edits:** orphaned T_tap removed
> and reference-path equation added; per-architecture thresholds at equal
> target overkill, limits derived from good-die population only; corrected
> trim rule (preserve A/B, shrink to F1); normalization validity safeguards
> (dual dark-current test, reference-minimum check, invalid bin);
> post-milestone priority order. See git history.

## Project Identity

**This is a production test engineering case study that uses silicon photonics
as the application domain.** It develops a simulation-based wafer-level test
methodology for a **simplified silicon-photonic optical path**.

**Central question (measurable form):**

> Under explicitly defined process variation and measurement uncertainty,
> what fault coverage can an on-chip optical monitor architecture achieve at
> a specified good-die overkill rate — and how much does reference
> normalization improve it?

**Secondary question:**

> Which modelled fault classes are fundamentally confounded by the available
> measurements? ("Detectable but not diagnosable" is a valid, valuable
> result.)

**Honesty rules (bake into all writing):**
- Never claim "production-ready." This is a *simulation-based evaluation* of
  a *conceptual* methodology.
- Never claim to have designed a fabricable transceiver.
- Simulated findings are conditional on the assumed distributions; state
  which conclusions depend strongly on them.
- The internal-source problem is investigated, not solved; the methodology is
  **source-agnostic by design**.
- All reported escape, overkill, and coverage results are calculated on
  **held-out Monte Carlo populations not used to select the test limits.**
- Primary test limits are derived from the **good-die calibration population
  only** (e.g., at a target overkill rate). Fault populations determine
  *achieved coverage after limits are fixed* — never used to optimize the
  limits, which would make results dependent on assumed defect severity.
- Never report coverage for a test that has no corresponding model.
- Fault-severity ranges are **simulation scenarios**, not claimed
  measurements of any commercial process.
- Do not force the simulation to produce fault classification the
  measurements cannot physically support (see F1/F4).

## Terminology (use consistently everywhere)

- **Monitor-path architecture** — a split path terminating in a monitor
  photodetector. NOT a loopback (no receiver chain modeled). Do not use
  "loopback" in the report.
- **Simplified silicon-photonic optical path** — not "transmitter–receiver
  path."
- **Proposed correlation strategy** — never "correlation result."
- **"Plasmonic"** in the report; the engineer's exact phrase "plasma
  photonics" preserved in `notes/`. No confirmation pending (contact
  lapsed, 2026-07-16).
- Transmission factors are **T_x** (linear ratios, 0–1), never L_x.

## Origin & Audience

Project stems from a conversation with a Marvell test engineer. His guidance:
optical test is moving from PCB/package level toward on-chip/wafer level
(known-good-die screening); on-chip paths mean lower parasitics and power;
the open question is what technology could serve as an on-chip test light
source; his hiring advice was to focus on **test procedures and
methodology**. Target audience: production test engineers. Vocabulary that
must appear naturally: DFT, fault coverage, test escapes, overkill,
guardbands, wafer sort, bins, yield, proposed wafer↔final-test correlation
strategy.

**(Amended 2026-07-16 — contact lapsed; no milestone email.)** The
light-source question lives on as Appendix A, reframed: it answers the
question any reviewer of this project would ask — "why not put the test
source on-chip?". The weeks-4–5 vertical slice remains a *complete minimum
study* and is still the stall-rule payload.

## Device Model

One lane, O-band (1310 nm), fixed-wavelength external calibrated laser as
assumed stimulus. **Modulator: Mach–Zehnder (MZM)-inspired behavioral
model** — fixed-wavelength source + voltage bias sweep is the natural MZM
test (ring variant = future work). Transfer function, fault definitions,
and test procedures must all correspond to the MZM; no hybrid features.

**Architecture (reference branch explicit; no downstream tap exists):**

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

**Measurement model (dimensionally correct):**

Optical powers (all T are linear power-transmission ratios, 0–1):

```
P_monitor_PD  = P_source · T_coupler · T_split,monitor · T_modulator(V) · T_waveguide
P_reference_PD = P_source · T_coupler · T_split,reference · T_reference_path
```

Note which factors are common-mode (P_source, T_coupler) — these are what
normalization can cancel; T_split asymmetry and per-branch path terms are
not common-mode.

Photocurrents (responsivity converts power to current; dark current and
noise are ADDITIVE; same form for both detectors with their own R, I_dark,
I_noise):

```
I_monitor   = R_monitor_PD  · P_monitor_PD  + I_dark,monitor  + I_noise,monitor
I_reference = R_reference_PD · P_reference_PD + I_dark,reference + I_noise,reference
```

**The two architectures under comparison (the central experiment):**

- **Architecture A (unnormalized):** decisions from `I_monitor` alone.
- **Architecture B (reference-normalized):**

```
M_norm = (I_monitor − I_dark,monitor) / (I_reference − I_dark,reference)
```

**Normalization validity safeguards (test-program thinking, mandatory):**
1. The dark-current test measures **both** photodetectors (both dark
   currents appear in M_norm).
2. M_norm is computed **only when**
   `I_reference − I_dark,reference > I_reference_min` (threshold defined in
   week 1 relative to reference-path noise). Otherwise assign a
   **"reference path / measurement invalid"** bin — never divide by a noisy
   near-zero denominator.

**Threshold discipline for the A/B comparison:** each architecture's metric
has different units and distributions, so **each derives its own test limit
independently** from the good-die calibration population **at the same
target overkill rate** (e.g., 0.5% good-die overkill for both). Coverage is
then compared on held-out evaluation populations. Never share a threshold
across architectures; never tune thresholds on fault populations.

## Fault Model (exactly five — do not add more)

MZM-consistent. Severity levels (mild/moderate/severe) are scenario
assumptions applied in the full build (NOT in the vertical slice).

| # | Fault | Expected signature | Detected by | Confounds / notes |
|---|-------|--------------------|-------------|-------------------|
| F1 | Increased waveguide loss | Reduced monitor photocurrent | Monitor-power test | Source power, coupling variation (Arch B targets these); **F4** |
| F2 | Extinction-ratio degradation | Reduced ER across bias sweep | Bias sweep | Bias calibration error |
| F3 | Quadrature/bias-point shift (MZM operating point) | Displaced transfer curve vs. V | Bias sweep | Temperature drift |
| F4 | Reduced photodetector responsivity | Reduced monitor photocurrent | Monitor-power test | **F1 — physically confounded, see below** |
| F5 | Increased dark current | Elevated dark reading | Dark-current test (laser off, both PDs) | Temperature |

**F1/F4 observability (explicit, honest):** a single measurement
`I ∝ T_waveguide · R_PD` cannot generally determine which factor changed.
Reference normalization removes source/coupling variation but does NOT
separate F1 from F4. Failing bin label: **"optical path / detector
degradation"** — never a pretended component-level diagnosis. Diagnosis
would require an additional bypass path or independent detector test
(future work by definition).

**Parameter sourcing discipline (week 1):**
- *Literature-grounded (cited):* representative responsivity, typical dark
  current, typical coupling loss, typical extinction ratio, representative
  waveguide propagation loss.
- *Scenario assumptions (labeled as such):* fault severities (e.g.,
  "moderate responsivity fault: −20%", "severe waveguide fault: +3 dB path
  loss", "bias fault: displacement of X% of sweep range").

## Variation & Noise Model (hierarchical — three levels)

A calibrated external laser does NOT vary independently per die; apparent
per-die variation is mostly per-touchdown coupling/alignment variation plus
slower drift.

- **Run-level:** laser power drift, instrument gain error, chuck temperature
  offset.
- **Wafer-level:** process-center shift, one mild radial gradient.
- **Die-level:** coupling/alignment variation per touchdown, detector
  responsivity variation, waveguide variation, measurement noise.

**Spatial model:** `x_i = μ + Δ_wafer + Δ_radial(r_i) + ε_i` — one
wafer-wide shift, one mild radial gradient, independent die term.
Deliberately minimal; it exists so wafer maps mean something (edge-region
overkill under a fixed limit; visibility of a process excursion).
Regional-yield claims are only allowed because this term exists.

## Populations (four kinds — statistical discipline)

1. **Calibration population** — estimate good-die distributions, choose
   per-architecture thresholds at the target overkill, set guardbands.
   (e.g., 5,000 good + 500/fault.)
2. **Evaluation population** — different random seed; used ONLY for reported
   overkill, escapes, per-fault coverage, ROC. Never for limit-setting.
3. **Diagnostic populations** — balanced fault mixes for ROC/coverage
   comparison (an instrument, not a wafer).
4. **Production-mix populations** — explicitly assumed prevalences run as
   sensitivity scenarios (high-yield / medium-yield / early-ramp). Report:
   outgoing quality and apparent yield depend on assumed prevalence;
   per-fault coverage and overkill are the directly interpretable results.

## Analysis (the centerpiece)

Test outputs: monitor photocurrent (Arch A), M_norm (Arch B), extinction
ratio, dark currents (both PDs), bias-point shift. Compute: limit derivation
(good-die population, equal target overkill per architecture); overkill and
escapes on held-out populations; per-fault coverage; ROC per metric; A-vs-B
comparison under source/coupling variation; sensitivity of results to
assumptions; named findings about confounds (F1 vs F4 chief among them);
frequency of the "reference invalid" bin.

**Test-time estimate:** parameterized scenarios only —
`t_die = t_contact + t_settle + n_bias·t_point + t_processing`.

**Continuity check:** in the flow for realism, NOT simulated, zero claimed
coverage.

## Virtual Wafer-Sort Flow

```
Continuity check [not simulated — realism only]
→ dark-current test (both PDs)
→ reference measurement (+ validity check → "reference invalid" bin if failed)
→ monitor-power measurement
→ modulator bias sweep
→ apply per-architecture limits (from calibration population)
→ assign pass/fail bin → record result
```

Bins include "optical path / detector degradation" (F1/F4 composite) and
"reference path / measurement invalid." Outputs: wafer maps (with spatial
model), bin summaries, yield by region, parameterized test-time scenarios,
failing-test distribution, escape-vs-overkill trade-off curves at multiple
guardband settings.

## Appendix A — Feasibility of an Integrated Optical Test Source (spec)

Unchanged from v3/v4. Survey-depth only (no band structures, device
simulation, fab process design, thermal modeling); 1–2 pages, ~2 evenings.
Frame: **"sufficient for test"** — enough stable, detectable optical power
to exercise structures during low-speed wafer test, NOT "replace the mission
laser." Must include the counterpoint: a test source fails if its variation
cannot be separated from DUT variation → ties directly to Architecture B
machinery. Table: **"Candidate optical-stimulus approaches"** (not
"materials"; categories are not equivalent — material family / device
format / mechanism / system architecture). Five rows: external calibrated
laser (baseline); heterogeneously integrated III-V (most credible integrated
option); telecom-wavelength III-V micro-emitter (one sentence: display-type
GaN micro-LEDs emit visible light and silicon waveguides are opaque below
~1.1 µm — keep the engineer's term "micro-LED" visible with this constraint
attached); plasmonically enhanced emitter (research-stage); Ge/GeSn or
Si-compatible emitter (longer-term). Ends with the decision rule (external
baseline; internal source preferable iff sufficient coupled power,
distinguishable from DUT variation, acceptable area/process cost, net
test-cost/alignment-time reduction) — never a declared winner. v3 report
framing sentence carries over verbatim.

## Deliverables (Definition of Done)

1. `report/report.md` — 10–15 pages: main study → Appendix A → Future Work.
2. `sim/` — reproducible numpy/scipy/matplotlib/pandas simulations;
   notebooks + importable module; fixed seeds.
3. Architecture diagram (splitter, reference PD, monitor path, test points).
4. Completed fault-coverage matrix (with F1/F4 composite bin).
5. Population plots, ROC curves, wafer maps, A-vs-B comparison plot.
6. `report/appendix-light-sources.md` — Appendix A per spec.
7. Production-style test-flow document (report section acceptable).
8. **Proposed correlation strategy** section (explicitly a proposal).
9. Optional only if all else done: 5-min demo video. No website.

**Minimum success criteria — the project is complete when it:**
1. Implements a dimensionally correct behavioral model.
2. Compares unnormalized and reference-normalized measurements at equal
   target overkill.
3. Derives limits on a good-die calibration population.
4. Evaluates performance on a separate held-out population.
5. Reports overkill, escapes, and coverage per modelled fault.
6. Identifies at least one measurement confound or blind spot.
7. States which conclusions depend strongly on assumed distributions.
8. Produces Appendix A without expanding into device design.

## Schedule (6–8 weeks part-time; degree project has priority)

- [x] **Week 1 — Define.** `docs/assumptions.md`: MZM transfer function and
      model assumptions; five fault definitions split into
      literature-grounded (cited) vs. scenario severities; hierarchical
      variation distributions with justification; spatial-model parameters;
      `I_reference_min` definition relative to reference-path noise; target
      overkill rate for threshold derivation (e.g., 0.5%).
- [x] **Weeks 2–3 — Nominal model.** Dimensionally correct behavioral model
      (all four equations), both architectures, sane end-to-end numbers (dB
      link budget sanity check), normalization validity logic.
- [x] **Weeks 4–5 — VERTICAL SLICE = minimum viable complete study.**
      One severity per fault, F1 and F4 only:
      nominal model → Architectures A and B → calibration population →
      held-out evaluation population → per-architecture thresholds at equal
      target overkill → escape and overkill numbers → one plot showing the
      effect of reference normalization. Appendix A drafted in parallel
      (2 evenings).
      **→ MILESTONE at end of week 5: A-vs-B result + Appendix A draft =
      complete, defensible mini-study (the stall-rule payload). Everything
      after is bonus.** *(2026-07-16: milestone email cancelled — contact
      lapsed; see Status Log.)*
      *Trim rule if squeezed:* **retain both Architectures A and B**, but
      reduce to F1 only, one severity, one metric, one target-overkill
      setting, one comparison figure. Carry the F1/F4 non-identifiability
      argument analytically; simulate F4 in the full build. (The A/B
      comparison is the experiment — it is never the thing trimmed.)
- [x] **Weeks 6–7 — Full build, in strict priority order:**
      1. Remaining fault models (F2, F3, F5; then severity levels)
      2. Held-out coverage results (full fault-coverage matrix, ROC)
      3. Guardband and sensitivity analysis (multiple settings,
         escape-vs-overkill curves, named findings incl. F1/F4)
      4. Wafer maps (spatial model)
      5. Production-mix scenarios
      Do NOT let wafer-map polish or production-mix scenarios delay items
      1–3. If time runs short, cut from the bottom of this list.
- [x] **Week 8 — Report + polish.** Report, clean repo, README. Demo video
      only if time permits. *(Video skipped — optional per plan.)*

**Stall rule:** if the degree project flares up, stop after the vertical
slice. It answers the central question end-to-end; ship it before going
dark.

## Explicitly OUT of scope (mention only in Future Work)

- Solving the integrated light source; any device-level source work
- Ring-modulator variant; tunable-laser spectral sweeps
- gdsfactory layout beyond what exists (frozen)
- 200G PAM4 eye/BER simulation; RF/PCB electromagnetic simulation
- Multi-lane / 1.6T modeling; receiver-chain modeling
- Physical wafer probing or hardware
- Claims of production readiness; real correlation data; representative
  fault-prevalence claims; production throughput claims
- Marvell product cost estimates (parameterized placeholders only)
- Diagnosing F1 vs F4 (requires an additional measurement path)

## Repo Notes

```
photonic-bist/
├── PLAN.md                  # this file (v4.1 — execution baseline)
├── README.md                # written last
├── docs/
│   ├── problem-statement.md # v2 exists; light edits (see below)
│   └── assumptions.md       # week 1 output
├── report/
│   ├── report.md
│   └── appendix-light-sources.md
├── sim/                     # THE CORE. notebooks + importable module
├── layout/                  # FROZEN (phase-0 grating coupler kept)
├── notes/                   # private; engineer's exact wording preserved
└── requirements.txt
```

**Problem-statement edits (small, cumulative):** swap "production-ready"
for "simulation-based evaluation"; light-source section points to
Appendix A; "loopback" → "monitor path"; correlation section retitled
"proposed correlation strategy." Do NOT rewrite from scratch.

## Working Rules for Claude Code Sessions

1. Read this file fully before acting; state which week/task we're in.
2. One scheduled item at a time; don't jump ahead without asking.
3. The statistical analysis is the project; prefer effort on
   limits/escapes/coverage over device-model fidelity.
4. Plain scientific Python only (numpy, scipy, matplotlib, pandas). No new
   heavyweight dependencies without asking.
5. Every notebook runs top-to-bottom clean with a fixed seed; calibration
   and evaluation populations use DIFFERENT seeds; evaluation populations
   are never used for limit-setting; limits are derived from good-die
   populations only. Enforce in code structure (separate generation
   functions with distinct seed arguments; limit-derivation functions accept
   only good-die data).
6. Dimensional discipline: optical power and photocurrent are different
   quantities; dark current and noise are additive; transmissions are T_x
   linear ratios; dB↔linear only through helper functions.
7. Normalization discipline: M_norm requires both dark currents and the
   `I_reference_min` validity check; invalid → "reference invalid" bin.
8. Per-architecture thresholds at equal target overkill; never share a
   threshold across architectures.
9. Keep research/writing outputs in `docs/`, `notes/`, or `report/` as
   markdown; capture first, polish later.
10. Commit at end of every session with a descriptive message.
11. Update the Status Log below before ending the session.
12. KLayout GUI: deferred indefinitely (layout frozen).
13. Appendix A hard boundary: if a session is simulating a device,
    calculating band structures, or modeling thermal behavior for the
    appendix — stop; out of scope by definition.
14. Never report a metric the model doesn't support: no coverage from the
    unsimulated continuity test, no F1-vs-F4 diagnosis, no production
    throughput numbers, no representative-yield claims from diagnostic
    populations.
15. **The plan is frozen at v4.1.** Implementation-driven changes only;
    log the modelling problem in the Status Log and raise it before
    changing scope.
16. Commit at end of session; the user pushes via VS Code — remind them, don't push.

## Status Log

| Date | Session summary | Next step |
|------|----------------|-----------|
| (from v1) | Phase 0 complete: repo, py3.12 venv, gdsfactory 9.45.0, hello-world grating coupler (GDS + PNG), committed | — |
| (from v1) | Phase 1 complete: problem-statement v2 drafted, committed | — |
| (v2) | Rescoped: simulation-based test methodology; layout frozen; 6–8 wk | — |
| (v3) | Appendix A fully specified; terminology protocol; source-agnostic framing | — |
| (v4) | Technical-review pass: two-equation model, MZM, A/B experiment, held-out populations, hierarchical variation, spatial model, vertical-slice milestone | — |
| (today) | **PLAN v4.1 — EXECUTION BASELINE, FROZEN.** Orphaned T_tap removed + reference-path equation added; per-architecture thresholds at equal target overkill, limits from good-die population only; trim rule corrected (A/B preserved, shrink to F1); dual dark-current test + I_reference_min validity check + "reference invalid" bin; post-milestone priority order added | Week 1: `docs/assumptions.md` per schedule |
| 2026-07-15 | **REPO RESET.** Original repo deleted; fresh start in `photonic-wafer-test/` with PLAN.md (v4.1) and `docs/problem-statement.md` carried over. Re-initialized git; created `docs/ report/ sim/ layout/ notes/` structure; new py3.12 venv with numpy/scipy/matplotlib/pandas only (no gdsfactory — layout frozen, phase-0 GDS lost with old repo); `requirements.txt` written; applied the four v4.1 problem-statement edits (simulation-based framing, Appendix A pointer, loopback→monitor path, "proposed correlation strategy") → bumped to v2.1. Committed as new baseline | Week 1: `docs/assumptions.md` per schedule |
| 2026-07-15 | **Week 1 draft.** `docs/assumptions.md` v1 drafted from `notes/parameter-research.md` hand-off: MZM transfer function with documented convention (notes' `+π` form put V0 at the null, not the max as stated — adopted the no-offset form, deviation documented in §3); five faults with literature/scenario split; three-level variation distributions; spatial radial terms on coupling + α; I_reference_min = 1 µA (revisit after first MC); target overkill 0.5% declared; link budget checks out (−8.2 dBm ≈ 128 µA monitor, ~41 µA reference). Every number cited or tagged (scenario assumption). Committed, NOT pushed (rule 16) | User: review assumptions.md + push; then Weeks 2–3 nominal model |
| 2026-07-15 | **Week 1 wrapped.** User squashed history into a single initial commit (`d23f888`) and pushed. This session: Week 1 checkbox ticked; `assumptions.md` header bumped draft→v1.0 (open items in its §11 stand); `README.md` created at user request — ahead of the week-8 "written last" schedule, will be revised in the polish pass; removed stray `h -u origin main` file (accidental git-log redirect from a mistyped push). Committed, NOT pushed (rule 16) | Weeks 2–3: nominal behavioral model in `sim/` |
| 2026-07-15 | **Week 1 GATE PASSED.** assumptions.md reviewed against gate criteria (all numbers tagged/cited, one MZM convention, I_reference_min = 1 µA, 0.5% overkill, link budget 128 µA ≈ hand-off's 127 µA); arithmetic re-verified. Two nits fixed: §7 wafer responsivity σ tagged as scenario value; §5 coupling-variation figures aligned with §7/§8 split. Week 1 closed | Weeks 2–3: nominal behavioral model in `sim/` |
| 2026-07-15 | **Weeks 2–3: nominal model built.** `sim/bist_model.py` (importable: dB↔linear helpers, four measurement equations, MZM transfer with V0=peak convention, M_norm + I_reference_min validity check, seed-required population stubs, link budget, `verify_nominal()` self-test) + `sim/nominal_model_demo.ipynb` (7 code cells, verified top-to-bottom via plain-python cell runner — jupyter not installed per rule 4). Nominal: −8.25 dBm → 127.15 µA monitor, 40.7 µA reference, M_norm 3.125 valid, ER 19.96 dB, peak at V0. **Modelling nit raised (rule 15):** assumptions §3 formula's true peak is T_IL·(1+m)/2 = 0.99·T_IL, so §5's "−8.21 dBm / 128 µA" (which treated the MZM stage as exactly T_IL) is 0.04 dB off the formula-exact −8.25/127.1; formula implemented as documented, §5 one-line clarification proposed, awaiting user OK. No fault injection / variation yet (week 4). Committed, NOT pushed (rule 16) | User: review + push; decide on §5 clarification; then week 4 vertical slice |
| 2026-07-16 | **assumptions.md §5 corrected (rule 15, user-approved):** MZM stage −4.00 → −4.04 dB (formula peak T_IL·(1+m)/2), budget now formula-exact −8.25 dBm / 127.1 µA; M_norm 127/41; verified by `verify_nominal()` | Weeks 4–5 vertical slice |
| 2026-07-16 | **Weeks 4–5 VERTICAL SLICE COMPLETE.** Hierarchical variation sampling (§7–§8 incl. radial terms) + F1/F4 injection (moderate) in `bist_model.py`; `simulate_population()` (seed REQUIRED), `derive_lower_limit()` (good-die calibration data only), `architecture_decisions()`. Populations: cal 5000 good (seed 20260410, limits only), held-out eval 5000 good + 1000 F1 + 1000 F4 (seeds 20260420–22). Results at 0.5% target overkill: held-out overkill A 0.76% / B 0.68% (above target — 25-wafer/5-run correlation limits quantile precision, named as the guardband problem); F1 coverage A 67.0% → B 92.4%; F4 coverage A 42.1% → B 51.8% (normalization can't cancel per-branch R variation — F4 gain comes only from spread reduction); reference-invalid bin 0 hits; good-die spread 11.2% → 8.6%. A-vs-B figure saved (`sim/figures/ab_comparison_vertical_slice.png`); `sim/vertical_slice.ipynb` runs top-to-bottom clean; weeks 2–3 notebook + `verify_nominal()` regression-clean. Stopped before wafer maps/severities/other faults per scope. Committed, NOT pushed (rule 16) | Appendix A draft (2 evenings) + milestone email; then weeks 6–7 full build |
| 2026-07-16 | **PLAN AMENDED (rule 15 — context change, not scope change).** Milestone email cancelled: contact with the Marvell engineer has lapsed. Weeks-4–5 milestone reworded (vertical slice remains the stall-rule payload); relationship-strategy paragraph replaced; plasmonics terminology protocol resolved ("plasmonic" in report, original wording preserved in `notes/`, no confirmation pending); Appendix A retained, reframed as the question any reviewer would ask ("why not put the test source on-chip?"). **Audience change: report/README now target a portfolio reader with no prior context — raises the framing bar for week 8 (motivation, vocabulary, and context must be self-contained).** | Weeks 6–7 full build, strict priority order |
| 2026-07-16 | **Weeks 6–7 item 1: all five fault models.** F2 (ER center → 15/10/6 dB), F3 (V0 ± 0.4/0.8/2.0 V, random sign), F5 (monitor dark ×5/20/100) added alongside F1/F4; full mild/moderate/severe ladders per §6. New `bias_point_estimate()` (fundamental-projection, resolves V0 below the 0.5 V sweep grid — argmax could not see F3-mild) → `bias_shift_V` metric column; `derive_upper_limit`/`derive_two_sided_limits`; `include_sweep` speed flag. Vertical-slice results regression-EXACT; both notebooks clean; fault smoke tests pass (F2 ER 19.6→10.0 dB, F3 \|shift\| 0.19→0.83 V, F5 dark 10.6→201 nA). `notes/findings.md` started (5 entries). Committed, NOT pushed | Item 2: full coverage matrix + ROC |
| 2026-07-16 | **Weeks 6–7 item 2: full coverage matrix + ROC.** `derive_limits()` (all metrics, 0.5% per-metric target, cal good dies only) + `apply_test_program()` (flow-ordered binning; B never passes reference-invalid). `sim/full_coverage.ipynb`: 5 faults × 3 severities × both archs on held-out pops (seeds 20260501/02, 20260510–24); matrix saved to `sim/results/coverage_matrix.csv`; ROC per metric (`roc_per_metric.png`). Headlines: moderate coverage A/B — F1 79.8/95.0, F2 100/100, F3 42.0/42.0, F4 45.0/53.0, F5 98.8/98.8; mild is weak everywhere (F1 ~22/16, F3 7, F4 2/10, F5 28); program-level overkill A 3.32% / B 3.64% (five 0.5% tails stack — finding F-6); F2-severe bins into the optical-path composite (flow-order attribution — F-7); 500-die fault pops = ~3 wafers → coverage carries wafer luck (F-8). findings.md now 8 entries | Item 3: guardband + sensitivity |
| 2026-07-16 | **Weeks 6–7 item 3: guardband + sensitivity.** `sim/guardband_sensitivity.ipynb` (clean, seeds 20260601–04, 20260699–). (1) Escape-vs-overkill sweep 0.1–5% target: **B dominates A for BOTH faults at equal achieved overkill** (at ~0.5%: F1 escape 46→7%, F4 76→39%) — the slice's modest F4 gain was a point-comparison artifact (F-10); deep-tail targets (0.1/0.2%) are quantile-noise-limited, not realized. (2) Calibration-size study, 30 replicate calibrations × {5,10,25,50} wafers vs fixed 20k held-out pop: A's 10–90% achieved-overkill band 0.06–1.61% @5 wafers → 0.27–0.80% @50 (group count rules, not die count); **B's band far tighter at every size (0.30–0.95% @5) — normalization stabilizes limit-setting itself** (F-9). Figures: `escape_vs_overkill.png`, `calibration_size_sensitivity.png`. findings.md now 10 entries | Item 4: wafer maps |
| 2026-07-16 | **Weeks 6–7 item 4: wafer maps.** Module: `wafer_die_positions()` grid (192 sites) + `positions=` plumbing (random-position path draw-sequence identical — regression verified). `sim/wafer_maps.ipynb` (clean, seeds 20260801–04): good-wafer bin maps A/B; edge-overkill over 50 good wafers — **A 3.1%→4.9% center→edge, B flat ~3.2–3.5%** (B cancels radial coupling, radial α survives — F-11); −1 dB coupling-excursion wafer — **A fails 77% (all overkill, excursion visible), B passes 97% (correct, excursion hidden), median I_reference −1.5 dB carries the signal → recommend per-wafer reference SPC** (F-12). Figures: `wafer_maps_good.png`, `edge_overkill.png`, `wafer_maps_excursion.png`. findings.md now 12 entries | Item 5: production-mix scenarios |
| 2026-07-16 | **Weeks 6–7 item 5: production-mix scenarios — FULL BUILD COMPLETE (items 1–5).** `sim/production_mix.ipynb` (clean, seeds 20260899–). Three assumed mixes (98/90/75% good, faults equal across F1–F5, severity 50/35/15): apparent yield A 95.8/89.2/83.3% vs B 95.7/88.8/81.8%; outgoing defective A 0.9/4.4/13.2% vs B 0.8/4.0/11.9% (prevalence-conditional, stated); high-yield fallout is ~72% overkill (F-14). Overkill column varies 3.1–5.2% across good pops — diagnosed: wafer-level V0 vs the two-sided bias window creates whole-wafer kill events, per-wafer overkill up to 72% (F-13). Figure `production_mix_bins.png`. findings.md now 14 entries | Week 8: report + Appendix A + README revision (portfolio audience) |
| 2026-07-17 | **WEEK 8 — PROJECT CLOSE-OUT.** (1) `report/report.md` (~13 pages, portfolio audience): full study incl. the B-vs-A program-overkill sign flip *investigated* via new `sim/program_overkill_check.ipynb` (30 replicate calibrations: expectation reverses, B 2.14% vs A 2.76% mean; item-2's +0.32% was quantile-draw luck) — every claim notebook-traceable. (2) `report/appendix-light-sources.md` **DRAFT — awaiting user review**; v3 verbatim framing sentence lost with old repo, flagged inside for restore. (3) README rewritten for the cold reader (headline results table, reading order, reproduction steps, honest scope). All 8 minimum success criteria met; all 7 notebooks verified top-to-bottom; schedule checkboxes closed (demo video skipped, optional). All 8 deliverables done (diagram = ASCII in report §3). Committed (3 commits), NOT pushed (rule 16) | User: review Appendix A draft + report, push. Project complete |
