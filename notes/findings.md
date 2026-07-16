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
trade).
