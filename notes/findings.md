# Named findings — running collection for the week-8 report

*Each entry: what was observed, where (notebook/commit), and why it matters
to a test engineer. Numbers are conditional on the assumptions.md v1.0
distributions unless stated otherwise.*

## F-1. Reference normalization buys coverage where the fault competes with coupling variation (vertical slice)

At equal 0.5% target overkill, held-out coverage of F1-moderate (+1.5 dB
path loss) improves from **67.0% (Arch A) to 92.4% (Arch B)**; F4-moderate
(−20% responsivity) only from **42.1% to 51.8%**. Mechanism: normalization
cancels the common-mode coupling/laser terms (good-die spread 11.2% →
8.6%), and F1's signature competes directly with that cancelled variation.
F4's responsivity term is per-branch — NOT common-mode — so B's smaller
gain comes purely from spread reduction. (`sim/vertical_slice.ipynb`)

## F-2. F1 and F4 are detectable but not diagnosable (by construction)

Both faults depress the same measured quantity (`I ∝ T_waveguide · R_PD`);
no measurement in the architecture separates them, with or without
normalization. Failing bin is the composite **"optical path / detector
degradation"**. Any claim finer than that would be fabricated. Diagnosis
requires an additional bypass path or independent detector test (future
work by definition).

## F-3. The guardband problem appears at calibration, not evaluation

Held-out overkill (A 0.76%, B 0.68%) exceeds the 0.5% target for both
architectures because the calibration population's 25 wafers / 5 runs of
hierarchical correlation limit the empirical quantile's precision. The
limit is only as good as the number of *independent groups* in calibration,
not the number of dies. Quantified in the item-3 sensitivity study.
(`sim/vertical_slice.ipynb`, extended in `sim/guardband_sensitivity.ipynb`)

## F-4. Sweep-grid resolution vs bias-point faults (F3): estimator choice matters

The 33-point / 0.5 V bias sweep cannot resolve F3-mild (0.4 V shift) by
peak-picking (argmax snaps to the grid). Projecting the sweep onto its
fundamental cos/sin components (`bias_point_estimate`) recovers V0 well
below grid resolution, is immune to additive offsets (dark) and to
amplitude scaling (gain/loss), and turns F3 into a two-sided parametric
test on `bias_shift_V`. Good-die bias-shift spread ≈ 0.27 V σ — set by real
V0 process variation, not by the estimator. A production program would do
the same thing (fit, not argmax). (`sim/bist_model.py::bias_point_estimate`)

## F-5. The dark-current test is noise-floor-limited against F5-mild

Good-die dark current (~10 nA lognormal) is measured through 20 nA additive
instrument noise, so the dark reading distribution is noise-dominated and
its upper tail is set by the instrument, not the device. F5-mild (×5 →
50 nA) sits inside that tail: expect weak mild-severity coverage on the
dark test regardless of limit placement. F5-moderate (200 nA) and severe
(1 µA) clear it. To be quantified in the item-2 coverage matrix; a real
program would average multiple dark readings to buy back SNR (test-time
trade). CONFIRMED in the item-2 matrix: F5 coverage 28% mild / 99% moderate
/ 100% severe (dark limit ≈ 66 nA is noise-set, ~6.6× the median device
dark current). (`sim/full_coverage.ipynb`)

## F-6. Program-level overkill stacks across tests

With every metric's limit at 0.5% per-metric target, the full program
(dark both PDs + power + ER + bias, plus B's validity check) rejects
**3.32% (A) / 3.64% (B)** of held-out good dies — the sum of five
near-disjoint tails, each also inflated by the finite-calibration effect
(F-3): per-test achieved overkill ran 0.5–1.1% against the 0.5% target.
A real program budgets a total overkill target and allocates it across
tests; the item-3 guardband analysis sweeps this. (`sim/full_coverage.ipynb`)

## F-7. Bin attribution follows flow order, not root cause

F2-severe (static ER degraded to 6 dB, m = 0.60) reduces MZM peak
transmission by ~1 dB, so those dies fail the monitor-power test *first*
and bin as "optical path / detector degradation" — the ER test never gets
attribution even though it would catch them (ER coverage is 100% in
isolation). Any yield-learning Pareto built from production bins inherits
the test program's flow order. Detection is unaffected; diagnosis labels
are. (`sim/full_coverage.ipynb`)

## F-8. Coverage estimates are group-count-limited, like limits

Each 500-die fault population spans only ~3 wafers / 1 run, so wafer- and
run-level variation shifts entire populations and per-fault coverage
numbers carry a few percent of "wafer luck" (visible as the F1-mild A-vs-B
crossover: A 21.6% vs B 16.0%, against the moderate-severity ordering).
The same hierarchical-correlation lesson as F-3, now on the fault side:
report coverage with group-aware uncertainty, or simulate more wafers.
(`sim/full_coverage.ipynb`)

## F-9. Guardband uncertainty quantified: group count rules, and normalization stabilizes calibration

30 replicate calibrations per size, 0.5% target, achieved overkill on a
fixed 20k held-out population: Arch A's 10–90% band is **0.06–1.61% with 5
calibration wafers**, still 0.27–0.80% at 50 wafers; dies/wafer constant
throughout, so the improvement tracks wafer/run count, not die count.
Second observation: **Arch B's band is far narrower at every size**
(0.30–0.95% at 5 wafers) because M_norm cancels the wafer-level coupling
shifts that dominate A's tail-quantile noise — reference normalization
makes the limit easier to SET, a distinct benefit from screening power.
Also: below ~0.5% target the achieved overkill is quantile-noise-limited;
deep-tail targets (0.1–0.2%) are not actually realized.
(`sim/guardband_sensitivity.ipynb`)

## F-10. At equal achieved overkill, B helps F4 more than the single-threshold view suggested

The escape-vs-overkill sweep shows B dominating A for BOTH faults at every
operating point: at ~0.5% achieved overkill, F1 escape 46% → 7% and F4
escape 76% → 39%. The vertical slice's modest F4 gain (42% → 52% coverage)
understated B's value because the two architectures' single thresholds
landed at different achieved overkill. Trade-off curves, not point
comparisons, are the fair instrument. (`sim/guardband_sensitivity.ipynb`)

## F-11. Edge dies pay a fixed-limit tax; normalization flattens but does not erase it

Over 50 held-out good wafers on the die grid, Architecture A's
program-level overkill rises **3.1% (center) → 4.9% (outer annulus)**
under fixed limits, because the §8 radial terms push good edge dies toward
limits derived mostly from interior dies. Architecture B is flat
(~3.2–3.5%): it cancels the radial *coupling* term, but the radial *α*
term rides the monitor branch only and survives normalization — B reduces,
not removes, the geographic bias. Radial-zone limits or edge guardbanding
would be the production response. (`sim/wafer_maps.ipynb`)

## F-12. Normalization hides common-mode process excursions — monitor the reference

A wafer with a −1.0 dB coupling process excursion (all dies GOOD): Arch A
fails **77%** of it (map lights up as optical-path bin — the excursion is
unmissable but every kill is overkill), Arch B passes **97%** (correct
screening — and no trace in the pass/fail record). The excursion is fully
visible one level up: median I_reference drops −1.5 dB on that wafer.
Recommendation for the test-flow section: keep B's normalized screening
AND trend I_reference per wafer/run (SPC on a measurement the flow already
takes) so common-mode excursions stay observable. Normalization trades
process visibility for screening accuracy unless the reference is itself
monitored. (`sim/wafer_maps.ipynb`)

## F-13. Wafer-correlated metrics turn fixed two-sided limits into whole-wafer kill events

The bias-shift metric's wafer-level V0 component (σ = 0.24 V) is a large
fraction of its two-sided window (±0.85 V at 0.5% target), so a wafer
whose V0 drew ~2σ dumps much of itself into the bias bin at once: observed
per-wafer overkill up to **72% on single good wafers**, making aggregate
overkill swing 3.1–5.2% between 15–20k-die good populations that share the
same limits. Two-sided parametric tests on wafer-correlated metrics need
wafer-aware limit-setting (or per-wafer referencing, the bias-test analog
of Architecture B). Third appearance of the group-count lesson
(F-3/F-8/F-9). (`sim/production_mix.ipynb`)

## F-14. Under assumed production mixes: healthy process → fallout is mostly overkill; outgoing quality rides on mild escapes

High-yield scenario (98% good, scenario assumption): ~71–73% of all failed
dies are good — overkill reduction beats coverage improvement when the
process is healthy. Outgoing defective fraction (0.8–13% across scenarios)
is driven by mild-severity escapes, since mild coverage is weak for every
fault and the assumed severity mix is half mild. Both statements are
conditional on the assumed prevalences; per-fault coverage and overkill
remain the interpretable results. Architecture B ships cleaner product at
similar overkill in all three mixes. (`sim/production_mix.ipynb`)
